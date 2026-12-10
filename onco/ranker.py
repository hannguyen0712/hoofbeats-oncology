from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import dataclass, field

import numpy as np
from scipy import sparse

from . import markers as mk
from .family import FAMILY_LATE, FAMILY_WEIGHT, kinship
from .kb import ROOT, AnnotationDB, Ontology

GENE_NEG_LR = 0.1      # a negative germline test of a disease's gene (the parent repo's LRRanker.GENE_NEG_LR)


def mix(lr, p):
    # likelihood ratio of a finding that is real with chance p
    return p * lr + (1.0 - p)


@dataclass
class Case:
    case_id: str
    present: list[str]
    absent: list[str] = field(default_factory=list)
    truth: list[str] = field(default_factory=list)
    genes: list[str] = field(default_factory=list)
    papers: list[str] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    @property
    def leak(self) -> frozenset[str]:
        return frozenset(self.papers)


@dataclass
class Ranking:
    diseases: list[str]
    log_scores: np.ndarray
    probs: np.ndarray
    order: np.ndarray

    def top(self, k=10):
        return [(self.diseases[i], float(self.probs[i])) for i in self.order[:k]]

    def rank_of(self, truth) -> int | None:
        return gold_rank(self.log_scores, np.array([d in truth for d in self.diseases]))


def gold_rank(s: np.ndarray, gold: np.ndarray) -> int | None:
    return int((s[~gold] >= s[gold].max()).sum()) + 1 if gold.any() else None


class LRRanker:
    def __init__(self, ont: Ontology, db: AnnotationDB, lr_floor=0.05, partial_weight=1.0, absent_weight=0.5,
                 absent_min_freq=0.8, gene_lr=0.0):
        self.ont, self.db = ont, db
        self.lr_floor, self.partial_weight, self.gene_lr = lr_floor, partial_weight, gene_lr
        self.absent_weight, self.absent_min_freq = absent_weight, absent_min_freq
        self.use_family, self.family_weight, self.family_late = False, FAMILY_WEIGHT, FAMILY_LATE
        self.use_markers, self.marker_lr = False, 100.0
        self._kin, self._targets = {}, {}
        self.diseases = sorted(db.names)
        self.d_index = {d: i for i, d in enumerate(self.diseases)}
        rows, cols, vals, nr, nc, ti = [], [], [], [], [], {}
        for j, d in enumerate(self.diseases):
            freq, _, neg = self.implied(d)
            for t, f in freq.items():
                rows.append(ti.setdefault(t, len(ti))); cols.append(j); vals.append(f)
            for t in neg:
                for x in ont.descendants(t):
                    nr.append(ti.setdefault(x, len(ti))); nc.append(j)
        shape = (len(ti), len(self.diseases))
        self.t_index = ti
        self.M = sparse.csr_matrix((np.array(vals, np.float32), (rows, cols)), shape=shape)
        self.NEG = sparse.csr_matrix((np.ones(len(nr), bool), (nr, nc)), shape=shape)
        self.bg = (np.asarray(self.M.sum(axis=1)).ravel() + 0.5) / (len(self.diseases) + 1)

    @contextmanager
    def settings(self, **kw):
        old = {k: getattr(self, k) for k in kw}
        self.__dict__.update(kw)
        try:
            yield self
        finally:
            self.__dict__.update(old)

    def implied(self, d: str, exclude: frozenset[str] = frozenset()):
        freq, refs, neg = {}, {}, set()
        for a in self.db.annotations(d, exclude):
            if a.negated:
                neg.add(a.hpo_id)
                continue
            for u in self.ont.ancestors(a.hpo_id):
                if u == ROOT or ROOT not in self.ont.ancestors(u):
                    continue
                if a.freq > freq.get(u, -1):
                    freq[u], refs[u] = a.freq, set(a.refs)
                elif a.freq == freq[u]:
                    refs[u] |= a.refs
        return freq, refs, neg

    def bg_of(self, t: str) -> float:
        i = self.t_index.get(t)
        return float(self.bg[i]) if i is not None else 0.5 / (len(self.diseases) + 1)

    def terms(self, c: Case, absent=False) -> list[str]:
        return list(dict.fromkeys(r for r in map(self.ont.resolve, c.absent if absent else c.present) if r))

    def reliability(self, c: Case) -> dict[str, float]:
        # resolved term -> chance the finding is real, for findings from a less reliable source (image descriptions,
        # c.meta["reliability"]); unlisted findings count fully. A finding real with chance p has likelihood ratio
        # p * LR + (1 - p): p = 1 counts fully, p = 0 is no information (as in the parent repo's source reliability)
        out = {}
        for t, p in (c.meta.get("reliability") or {}).items():
            u = self.ont.resolve(t)
            if u:
                out[u] = max(0.0, min(1.0, float(p)))
        return out

    def gene_negative(self, c: Case) -> np.ndarray:
        # a germline test that found no causal variant in these genes: their diseases 10x less likely (lowers, does not
        # rule out: a negative result is uninformative unless a relative's known variant was tested). A gene also
        # reported with a causal variant is not counted as negative
        genes = [g for g in c.meta.get("genes_negative") or [] if g not in set(c.genes)]
        return self.gene_vector(genes) * math.log(GENE_NEG_LR) if genes else np.zeros(len(self.diseases))

    def gene_vector(self, genes) -> np.ndarray:
        v = np.zeros(len(self.diseases), bool)
        for g in genes:
            for d in self.db.gene_diseases.get(g, ()):
                v[self.d_index[d]] = True
        return v

    def score(self, c: Case, exclude: frozenset[str] = frozenset()) -> Ranking:
        n = len(self.diseases)
        s = np.zeros(n)
        rel = self.reliability(c)
        for t in self.terms(c):
            s += np.log(mix(self.term_lr(t), rel.get(t, 1.0)))
        for t in self.terms(c, absent=True):
            i = self.t_index.get(t)
            if i is None:
                continue
            lr, bg = np.ones(n), min(self.bg[i], 0.99)
            lr[self.NEG[i].toarray().ravel()] = 1 / (1 - bg)
            row = self.M[i]
            ok = row.data >= self.absent_min_freq
            lr[row.indices[ok]] = (1 - row.data[ok]) / (1 - bg)
            s += self.absent_weight * np.log(mix(np.maximum(lr, self.lr_floor), rel.get(t, 1.0)))
        gene = self.gene_vector(c.genes) * (math.log(self.gene_lr) if self.gene_lr else 0.0) + self.gene_negative(c)
        mv = self.marker_vec(c)
        s += gene + mv
        if self.use_family:
            s += self.family_vec(c)
        for d in {d for r in exclude for d in self.db.ref_index.get(r, ())}:
            j = self.d_index[d]
            s[j] = sum(x["log_lr"] for x in self.contributions(c, d, exclude)) + gene[j] + mv[j]
            if self.use_family:
                s[j] += self.family_lr(c, d, exclude)
        p = np.exp(s - s.max())
        return Ranking(self.diseases, s, p / p.sum(), np.lexsort((np.arange(n), -s)))

    def term_lr(self, t: str) -> np.ndarray:
        n = len(self.diseases)
        anc = [self.t_index[u] for u in self.ont.ancestors(t) if u in self.t_index]
        lr = np.full(n, self.lr_floor)
        if anc:
            ratio = self.M[anc].toarray() / self.bg[anc][:, None]
            if self.partial_weight != 1.0:
                w = np.array([1.0 if i == self.t_index.get(t) else self.partial_weight for i in anc])[:, None]
                ratio = np.where(ratio > 0, ratio ** w, 0.0)
            lr = np.maximum(ratio.max(axis=0), self.lr_floor)
        if t in self.t_index:
            lr[self.NEG[self.t_index[t]].toarray().ravel()] = self.lr_floor
        return lr

    def term_lr_one(self, t: str, freq: dict, lacks: set) -> tuple[float, str | None]:
        best, u_best = self.lr_floor, None
        for u in sorted(self.ont.ancestors(t)):
            if u in freq and (v := (freq[u] / self.bg_of(u)) ** (1.0 if u == t else self.partial_weight)) > best:
                best, u_best = v, u
        return (self.lr_floor, None) if t in lacks else (best, u_best)

    def relatives(self, c: Case) -> list[dict]:
        out = []
        for x in c.meta.get("relatives") or []:
            ts = [u for u in dict.fromkeys(map(self.ont.resolve, x.get("terms", ()))) if u]
            if ts:
                out.append({"relative": x.get("relative", ""), "degree": x.get("degree"), "sibling": bool(x.get("sibling")),
                            "terms": ts, "age": x.get("age"), "side": x.get("side", ""), "sex": x.get("sex", "")})
        return out

    def _modes(self, d: str) -> set[str]:
        return self.db.inherit.get(d, set())

    def _family_p(self, rel: dict) -> float:
        late = rel["age"] is not None and rel["age"] >= 50
        return self.family_weight * (self.family_late if late else 1.0)

    def family_vec(self, c: Case) -> np.ndarray:
        out = np.zeros(len(self.diseases))
        for rel in self.relatives(c):
            key = (rel["degree"], rel["sibling"])
            if key not in self._kin:
                self._kin[key] = np.array([kinship(self._modes(d), *key) for d in self.diseases])
            p = np.minimum(self._kin[key] * self._family_p(rel), 1.0)
            for t in rel["terms"]:
                out += np.log(p * self.term_lr(t) + 1.0 - p)
        return out

    def family_lr(self, c: Case, d: str, exclude: frozenset[str] = frozenset()) -> float:
        freq, _, neg = self.implied(d, exclude)
        lacks = set().union(*(self.ont.descendants(t) for t in neg)) if neg else set()
        out = 0.0
        for rel in self.relatives(c):
            p = min(kinship(self._modes(d), rel["degree"], rel["sibling"]) * self._family_p(rel), 1.0)
            for t in rel["terms"]:
                out += math.log(p * self.term_lr_one(t, freq, lacks)[0] + 1.0 - p)
        return out

    def marker_vec(self, c: Case) -> np.ndarray:
        out = np.zeros(len(self.diseases))
        if not self.use_markers:
            return out
        for m in c.meta.get("markers") or []:
            key = tuple(m["families"])
            if key not in self._targets:
                self._targets[key] = mk.targets(self.db.names, key)
            for d in self._targets[key]:
                out[self.d_index[d]] += math.log(m["p"] * self.marker_lr + 1.0 - m["p"])
        return out

    def contributions(self, c: Case, d: str, exclude: frozenset[str] = frozenset()) -> list[dict]:
        freq, refs, neg = self.implied(d, exclude)
        lacks = set().union(*(self.ont.descendants(t) for t in neg)) if neg else set()
        out, rel = [], self.reliability(c)
        for t in self.terms(c):
            best, u_best = self.term_lr_one(t, freq, lacks)
            p = rel.get(t, 1.0)
            out.append({"term": t, "present": True, "log_lr": math.log(mix(best, p)), "kb_term": u_best,
                        "freq": freq.get(u_best), "refs": sorted(refs.get(u_best, ())), "reliability": p})
        for t in self.terms(c, absent=True):
            if t not in self.t_index:
                continue
            bg = min(self.bg_of(t), 0.99)
            counts = t in freq and freq[t] >= self.absent_min_freq
            lr = (1 - freq[t]) / (1 - bg) if counts else (1 / (1 - bg) if t in lacks and t not in freq else 1.0)
            p = rel.get(t, 1.0)
            out.append({"term": t, "present": False,
                        "log_lr": self.absent_weight * math.log(mix(max(lr, self.lr_floor), p)),
                        "kb_term": t if counts else None, "freq": freq.get(t) if counts else None,
                        "refs": sorted(refs.get(t, ())) if counts else [], "reliability": p})
        return out

    def evidence(self, c: Case, d: str, exclude=frozenset(), k=6) -> list[str]:
        name, out = self.db.names[d], []
        for x in sorted(self.contributions(c, d, exclude), key=lambda x: -abs(x["log_lr"]))[:k]:
            if abs(x["log_lr"]) < 0.1:
                continue
            pt, lr = self.ont.name(x["term"]), math.exp(x["log_lr"])
            if x["present"] and x["kb_term"]:
                via = "" if x["kb_term"] == x["term"] else f" (via '{self.ont.name(x['kb_term'])}')"
                txt = f"Has '{pt}'; {name} shows this in ~{x['freq']:.0%} of cases{via}. LR {lr:.2f}"
            elif x["present"]:
                txt = f"Has '{pt}', not described for {name}. LR {lr:.2f}"
            elif x["kb_term"]:
                txt = f"Lacks '{pt}', which {name} shows in ~{x['freq']:.0%} of cases. LR {lr:.2f}"
            else:
                txt = f"Lacks '{pt}', consistent with {name}. LR {lr:.2f}"
            if x.get("reliability", 1.0) < 1.0:
                txt += f" (image finding, counted at {x['reliability']:.0%})"
            out.append(txt + (f" [{', '.join(x['refs'])}]" if x["refs"] else ""))
        return out


def _entropy(p):
    p = np.clip(p, 1e-12, 1)
    return -(p * np.log2(p)).sum(axis=-1)


def next_findings(r: LRRanker, ranking: Ranking, c: Case, exclude=frozenset(), top_k=20, n=5, noise=0.02):
    top = ranking.top(top_k)
    ds = [d for d, _ in top]
    p = np.array([x for _, x in top] + [max(0.0, 1 - sum(x for _, x in top))])
    p /= p.sum()
    profiles = [r.implied(d, exclude)[0] for d in ds]
    known = set()
    for t in r.terms(c):
        known |= r.ont.ancestors(t)
    for t in r.terms(c, absent=True):
        known |= r.ont.descendants(t)
    cands = sorted({t for prof in profiles for t in prof} - known)
    if not cands:
        return []
    F = np.clip([[prof.get(q, 0) for prof in profiles] + [r.bg_of(q)] for q in cands], noise, 1 - noise)
    yes = F @ p
    eig = _entropy(p) - yes * _entropy(F * p / yes[:, None]) - (1 - yes) * _entropy((1 - F) * p / (1 - yes)[:, None])
    return [(cands[i], float(eig[i])) for i in np.argsort(-eig, kind="stable")[:n] if eig[i] > 1e-3]
