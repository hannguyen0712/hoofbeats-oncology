from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

import numpy as np

from .cases import load_phenopackets
from . import part4
from .cps import CPS, FLAG
from .kb import AnnotationDB, Ontology
from .ranker import Case, LRRanker, gold_rank, next_findings
from .similar import CaseLibrary, ProfileMatcher

BETA, LAMBDA, GENE_LR = 48.0, 48.0, 1e10


class Engine:
    def __init__(self, kb="data/kb", library="data/phenopacket-store", log=print):
        kb = Path(kb)
        self.ont = Ontology(kb / "hp.obo")
        db = AnnotationDB(kb / "phenotype.hpoa", self.ont, kb / "genes_to_disease.txt", (2.0, 0.5))
        dbc = AnnotationDB(kb / "phenotype.hpoa", self.ont, kb / "genes_to_disease.txt", (8.0, 0.2))
        self.r = LRRanker(self.ont, db)
        self.rc = LRRanker(self.ont, dbc, lr_floor=0.2, partial_weight=0.25)
        self.cases = [c for c in load_phenopackets(library) if c.present and any(t in db.names for t in c.truth)]
        self.profiles, self.library = ProfileMatcher(self.rc), CaseLibrary(self.rc, self.cases)
        self.cps = CPS(self.r)
        log(f"[kb] HPO {self.ont.version}, annotations {db.version}: {len(db.names)} diseases, "
            f"{len(self.cps.diseases)} cancer predisposition syndromes, {len(self.cases)} published patients")

    def combined(self, c: Case, exclude=frozenset(), genes=True) -> np.ndarray:
        bare = replace(c, genes=[])
        s = (self.rc.score(bare, exclude).log_scores + BETA * self.profiles.scores(bare, exclude)
             + LAMBDA * self.library.disease_scores(bare))
        return s + math.log(GENE_LR) * self.rc.gene_vector(c.genes) if genes else s

    def ids(self, s: np.ndarray) -> list[str]:
        return [self.rc.diseases[i] for i in np.lexsort((np.arange(len(s)), -s))]

    def ranks(self, c: Case, exclude=frozenset()) -> dict:
        g = np.array([d in c.truth for d in self.r.diseases])
        s0, gl = self.combined(c, exclude, genes=False), math.log(GENE_LR) * self.rc.gene_vector(c.genes)
        bare = replace(c, genes=[])
        with self.r.settings(gene_lr=100.0):
            rg = self.r.score(c, exclude).rank_of(c.truth)
        cps_only = np.where(self.cps.mask, s0, -np.inf)
        p = self.r.score(bare, exclude)
        return {"ranker": p.rank_of(c.truth), "ranker + gene": rg, "combined": gold_rank(s0, g),
                "combined + gene": gold_rank(s0 + gl, g),
                "among syndromes": gold_rank(cps_only, g) if self.cps.mask[g].any() else None,
                "share": self.cps.share(p.probs), "order": self.ids(s0)}

    def assess(self, c: Case, exclude=None, k=8) -> dict:
        exclude = c.leak if exclude is None else exclude
        bare, r, cps = replace(c, genes=[]), self.r, self.cps
        ranking = r.score(bare, exclude)
        order = self.ids(self.combined(c, exclude, genes=False))
        near = self.library.nearest(bare)
        pos = {d: i for i, d in enumerate(order, 1)}
        share = cps.share(ranking.probs)
        tum = set(cps.tumours(c))

        def similar(d):
            return near.get(self.rc.d_index[d])
        out = {
            "case": c.case_id, "papers": c.papers,
            "meta": {k: v for k, v in c.meta.items() if k != "quotes" and v not in ([], "", None)}, "genes": c.genes,
            "truth": [{"id": t, "name": r.db.names.get(t, t)} for t in c.truth],
            "present": [{"id": t, "term": self.ont.name(t), "tumour": t in tum} for t in r.terms(c)],
            "absent": [{"id": t, "term": self.ont.name(t)} for t in r.terms(c, absent=True)],
            "flag": {"share": share, "refer": share >= FLAG, "threshold": FLAG},
            "syndromes": [{"id": d, "name": r.db.names[d], "rank": pos[d], "genes": sorted(cps.genes(d)),
                           "spectrum": cps.spectrum(d, c, exclude), "similar": similar(d)}
                          for d in [d for d in order if d in cps.diseases][:5]],
            "panel": cps.panel(order), "panel_top_only": cps.panel(order, families=False),
            "combined": [{"id": d, "name": r.db.names[d], "cps": d in cps.diseases, "similar": similar(d)} for d in order[:k]],
            "ranker": [{"id": d, "name": r.db.names[d], "probability": p, "cps": d in cps.diseases,
                        "evidence": r.evidence(bare, d, exclude), "grounded": part4.explain(r, bare, d, exclude)["kept"]}
                       for d, p in ranking.top(k)],
            "next_findings": [{"term": self.ont.name(t), "bits": b} for t, b in next_findings(r, ranking, bare, exclude)],
        }
        if c.genes:
            out["after_gene"] = [{"id": d, "name": r.db.names[d]} for d in self.ids(self.combined(c, exclude))[:5]]
        if c.truth:
            out["ranks"] = {kk: v for kk, v in self.ranks(c, exclude).items() if kk not in ("order", "share")}
            out["evaluable"] = any(r.db.annotations(t, exclude) for t in c.truth if t in r.db.names)
        return out


def text(a: dict) -> str:
    L = [f"Case {a['case']}" + (f" ({', '.join(a['papers'])})" if a["papers"] else "")]
    L += [f"  {k}: {v}" for k, v in a["meta"].items()
          if k not in ("path", "quotes", "family_findings", "uncertain_findings", "source")]
    for k, label in (("family_findings", "Family history (shown, not scored)"), ("uncertain_findings", "Uncertain (not scored)")):
        if a["meta"].get(k):
            L.append(f"  {label}: " + "; ".join(a["meta"][k]))
    L.append("Findings: " + "; ".join(t["term"] + (" [tumour]" if t["tumour"] else "") for t in a["present"]))
    if a["absent"]:
        L.append("Absent: " + "; ".join(t["term"] for t in a["absent"]))
    f = a["flag"]
    L.append(f"\nCancer predisposition: {f['share']:.1%} of probability on syndromes; "
             + ("GERMLINE REVIEW SUGGESTED" if f["refer"] else "below the referral threshold") + f" ({f['threshold']:.1%})")
    L.append("Germline genes to consider: " + (", ".join(a["panel"]) or "none"))
    L.append("\nLeading syndromes (rank in the full list; tumour types annotated in HPO, not lifetime risks):")
    for s in a["syndromes"]:
        L.append(f"  #{s['rank']} {s['name']} ({s['id']}; {', '.join(s['genes']) or 'no gene'})")
        if s["spectrum"]:
            L.append("      " + "; ".join(x["term"] + (" (present)" if x["present"] else " (absent)" if x["absent"] else "")
                                          for x in s["spectrum"]))
    L.append("\nCombined ranking (findings, disease profiles, similar published patients):")
    for i, d in enumerate(a["combined"], 1):
        sim = d["similar"]
        L.append(f"  {i}. {d['name']} ({d['id']})" + (" [CPS]" if d["cps"] else "")
                 + (f" - closest patient {sim['case_id']}, similarity {sim['similarity']:.2f}" if sim else ""))
    L.append("\nRanker (probabilities and evidence):")
    for i, d in enumerate(a["ranker"][:5], 1):
        L.append(f"  {i}. {d['name']} ({d['id']}) {d['probability']:.1%}" + (" [CPS]" if d["cps"] else ""))
        g = [s for sec in ("supports", "against") for s in d.get("grounded", {}).get(sec, [])]
        L += [f"       - [{s['grade']}] {s['text']}" for s in g[:4]] if g else [f"       - {e}" for e in d["evidence"][:4]]
    if a["next_findings"]:
        L.append("\nMost informative findings to check: " + "; ".join(f"{x['term']} ({x['bits']:.2f} bits)" for x in a["next_findings"]))
    if "after_gene" in a:
        L.append(f"\nWith the reported gene ({', '.join(a['genes'])}): " + "; ".join(d["name"] for d in a["after_gene"][:3]))
    if "ranks" in a:
        L.append("\nTrue diagnosis " + ", ".join(t["name"] for t in a["truth"]) + ": "
                 + ", ".join(f"{k} #{v}" for k, v in a["ranks"].items() if v is not None)
                 + ("" if a["evaluable"] else " (not evaluable: known only from this patient's paper)"))
    return "\n".join(L)
