from __future__ import annotations

import math
import re
from dataclasses import replace
from pathlib import Path

import numpy as np

from .cases import load_phenopackets
from . import part4
from . import family as fh
from . import predisposition as pr
from .cps import CPS, FLAG
from .markers import GENES as MARKER_GENES
from .kb import AnnotationDB, Ontology
from .ranker import Case, LRRanker, gold_rank, next_findings
from .tests_next import next_tests
from .similar import CaseLibrary, ProfileMatcher

BETA, LAMBDA, GENE_LR = 48.0, 48.0, 1e10
WEIGHTS = {"tumour_age": 4.0, "pedigree": 8.0}             # tuned on the dev case-report notes (onco notes --tune)
CALIB, DIFFERENTIAL = (5.18, 0.667), 20
USE_MARKERS = False
PROFILE_SHRINK = 0.0     # k > 0 scales the profile score by n / (n + k), n = the disease's annotations; off (see scripts/profile_shrink.py)
TIER2_SHARE = 0.85      # no criterion met: share on syndromes for "consider review"; best sensitivity at >= 85% dev specificity


def calibrated(s: np.ndarray, calib=CALIB, k=DIFFERENTIAL) -> np.ndarray:
    # the parent repo's website %: softmax(score / T), the top k rescaled to share `inside` (similar.CombinedRanker.CALIB)
    t, inside = calib
    p = np.exp((s - s.max()) / t)
    top = np.zeros(len(s), bool)
    top[np.lexsort((np.arange(len(s)), -s))[:k]] = True
    return np.where(top, p / p[top].sum() * inside, p / max(p[~top].sum(), 1e-300) * (1 - inside))


def with_gene(s: np.ndarray, hit: np.ndarray) -> np.ndarray:
    # a pathogenic variant conditions the differential on the gene: its diseases first, in score order, then the rest.
    # A fixed log(GENE_LR) can be outweighed by the similarity terms, so the offset also covers the score's whole range
    if not hit.any():
        return s
    return s + hit * (float(np.ptp(s)) + math.log(GENE_LR))


def own_paper_only(r, c, d, exclude) -> list[str]:
    """The patient's findings that link to disease d only through the patient's own papers (removed before scoring)."""
    if not exclude:
        return []
    def hits(annos):
        ids = {a.hpo_id for a in annos}
        return {t for t in r.terms(c) if t in ids or ids & set(r.ont.ancestors(t))}
    return [r.ont.name(t) for t in sorted(hits(r.db.annos.get(d, [])) - hits(r.db.annotations(d, exclude)))]


CHOMPRET = "Revised Chompret criteria (Bougeard et al., J Clin Oncol 2015)"
TRUSTED = 0.5          # findings with a lower reliability (image descriptions) are left out of the referral criteria and
                       # of the similarity to disease profiles and published patients; the ranker mixes them in


def trusted(c: Case) -> Case:
    """The case without its less reliable findings (onco.images): image findings never meet a referral criterion or
    drive the profile similarity on their own; the likelihood-ratio ranker still counts them at their reliability."""
    rel = c.meta.get("reliability") or {}
    if not rel:
        return c
    ok = lambda t: float(rel.get(t, 1.0)) >= TRUSTED
    return replace(c, present=[t for t in c.present if ok(t)], absent=[t for t in c.absent if ok(t)])


def tumour_guidelines(r, c) -> list[dict]:
    """Tumours that warrant germline testing on their own, and the Revised Bethesda criteria (hoofbeats.oncology,
    resources/germline_tumours.tsv). Empty if the hoofbeats package is not available."""
    try:
        from .reader import _hoofbeats
        _hoofbeats()
        from hoofbeats import oncology as hb_onc
    except (SystemExit, ImportError):
        return []
    return hb_onc.tumour_rules(r, c)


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
        for x in (self.r, self.rc):
            x.use_family, x.use_markers = True, USE_MARKERS
        self.weights = dict(WEIGHTS)
        self.profile_shrink = PROFILE_SHRINK
        self.profile_size = np.array([len(dbc.annos.get(d, [])) for d in self.rc.diseases], float)
        self.risk_genes = pr.syndrome_genes(self.rc)
        log(f"[kb] HPO {self.ont.version}, annotations {db.version}: {len(db.names)} diseases, "
            f"{len(self.cps.diseases)} cancer predisposition syndromes, {len(self.cases)} published patients")

    def combined(self, c: Case, exclude=frozenset(), genes=True, evidence=True) -> np.ndarray:
        bare = replace(c, genes=[])
        sure = trusted(bare)
        prof = self.profiles.scores(sure, exclude)
        if self.profile_shrink:
            prof = prof * self.profile_size / (self.profile_size + self.profile_shrink)
        s = self.rc.score(bare, exclude).log_scores + BETA * prof + LAMBDA * self.library.disease_scores(sure)
        if evidence:
            s = s + sum(self.weights[k] * v for k, v in self.evidence(c).items() if self.weights.get(k))
        return with_gene(s, self.rc.gene_vector(c.genes)) if genes else s

    def evidence(self, c: Case) -> dict[str, np.ndarray]:
        # log likelihood ratios from published carrier risks, for the syndromes that have them (pr.syndrome_genes)
        age = re.search(r"\d+(?:\.\d+)?", str(c.meta.get("age") or ""))
        age, sex = (float(age.group()) if age else None), str(c.meta.get("sex") or "").lower()
        tumours, rel = self.cps.tumours(c), pr.with_side(self.r.relatives(c))
        out = {k: np.zeros(len(self.rc.diseases)) for k in ("tumour_age", "pedigree")}
        per_gene = {"tumour_age": {g: pr.tumour_log_lr(self.ont, g, tumours, age, sex) for g in pr.risk_genes()},
                    "pedigree": {g: pr.pedigree_log_lr(self.ont, g, rel) for g in pr.risk_genes()}}
        for d, genes in self.risk_genes.items():
            for k, by_gene in per_gene.items():
                out[k][self.rc.d_index[d]] = math.log(sum(math.exp(by_gene[g]) for g in genes) / len(genes))
        return out

    def ids(self, s: np.ndarray) -> list[str]:
        return [self.rc.diseases[i] for i in np.lexsort((np.arange(len(s)), -s))]

    def ranks(self, c: Case, exclude=frozenset()) -> dict:
        g = np.array([d in c.truth for d in self.r.diseases])
        s0, hit = self.combined(c, exclude, genes=False), self.rc.gene_vector(c.genes)
        bare = replace(c, genes=[])
        with self.r.settings(gene_lr=100.0):
            rg = self.r.score(c, exclude).rank_of(c.truth)
        cps_only = np.where(self.cps.mask, s0, -np.inf)
        with self.r.settings(use_family=False):
            p = self.r.score(bare, exclude)
        order = self.ids(s0)
        return {"ranker": p.rank_of(c.truth), "ranker + gene": rg, "combined": gold_rank(s0, g),
                "combined + gene": gold_rank(with_gene(s0, hit), g),
                "among syndromes": gold_rank(cps_only, g) if self.cps.mask[g].any() else None,
                "among syndrome families": self.cps.family_rank(order, c.truth),
                "ranker among syndrome families": self.cps.family_rank([self.r.diseases[i] for i in p.order], c.truth),
                "share": self.cps.share(p.probs), "order": order}

    def referral(self, c: Case, exclude=frozenset()) -> dict:
        # the referral flag and everything that can raise it, without the ranking's explanations. Image findings
        # (less reliable) are left out: a vision model's description never meets a criterion on its own
        r, cps, c = self.r, self.cps, trusted(c)
        with r.settings(use_family=False):
            share = cps.share(r.score(replace(c, genes=[]), exclude).probs)
        rel, marks = pr.with_side(r.relatives(c)), c.meta.get("markers") or []
        age = re.search(r"\d+(?:\.\d+)?", str(c.meta.get("age") or ""))
        age, sex, text = float(age.group()) if age else None, str(c.meta.get("sex") or "").lower(), c.meta.get("text") or ""
        tumours, ages = cps.tumours(c), c.meta.get("finding_ages") or {}
        rules = fh.rules(self.ont, tumours, rel, age, ages) if rel else []
        whole = pr.patient_rules(self.ont, r.terms(c), tumours, age, text, rel)
        if tumours and not any(x["rule"].startswith("Chompret") for x in rules):
            # Chompret's criteria that need no relative (ACC or choroid plexus tumour, breast cancer before 31); these
            # were skipped when no relative was recorded. "Two Li-Fraumeni tumours" is left to the two-primaries rule:
            # without a relative, two tumour terms are too often one tumour named twice (sarcoma, Ewing sarcoma)
            whole += [dict(x, source=CHOMPRET) for x in fh.rules(self.ont, tumours, [], age, ages)
                      if x["rule"].startswith("Chompret") and not x["reason"].startswith("two or more")]
        pm = pr.premm5(self.ont, tumours, age, sex, text, rel)
        if pm and pm["test"]:
            whole.append({"rule": "PREMM5 2.5% or more (Lynch)", "genes": ["MLH1", "MSH2", "MSH6", "PMS2", "EPCAM"],
                          "source": pr.PREMM5_SRC, "reason": f"PREMM5 {pm['probability']:.1%}"})
        age_ev = [{"gene": g, "tumour": self.ont.name(t), "lr": lr} for g in pr.risk_genes() for t in tumours
                  if (lr := pr.age_lr(self.ont, g, t, age, sex)) is not None]
        alone = tumour_guidelines(r, c)
        tier = "criteria" if (rules or marks or whole or alone) else "pattern" if share >= TIER2_SHARE else "low"
        return {"share": share, "refer": tier != "low", "tier": tier, "tier_threshold": TIER2_SHARE, "threshold": FLAG,
                "rules": rules, "markers": marks, "patient_rules": whole, "tumour_rules": alone, "premm5": pm, "relatives": rel,
                "age_evidence": sorted(age_ev, key=lambda x: -x["lr"]),
                "yield": self._yield(tumours, age, sex, rel, marks, pm) if tumours else None,
                "pedigree_evidence": sorted(({"gene": g, "lr": math.exp(pr.pedigree_log_lr(self.ont, g, rel))}
                                             for g in pr.risk_genes()) if rel else [], key=lambda x: -x["lr"])}

    def _yield(self, tumours, age, sex, rel, marks, pm) -> dict:
        # the panel model, or a direct published estimate when one is higher: PREMM5 (Lynch), or the germline fraction of
        # the tumour result updated by the family history for that syndrome's genes
        y = pr.expected_yield(self.ont, tumours, age, sex, rel)
        cands = [(pm["probability"], "PREMM5")] if pm and pm["lynch_cancer"] else []
        for m in marks:
            genes = [g for f in m["families"] for g in MARKER_GENES.get(f, []) if g in pr.risk_genes()]
            lr = (sum(math.exp(pr.pedigree_log_lr(self.ont, g, rel)) for g in genes) / len(genes)) if genes else 1.0
            odds = m["p"] / max(1e-9, 1 - m["p"]) * lr
            cands.append((odds / (1 + odds), f"{m['marker']} with the family history"))
        for p, why in cands:
            if p > y["yield"]:
                y["yield"], y["driver"] = p, why
        return y

    def assess(self, c: Case, exclude=None, k=8) -> dict:
        exclude = c.leak if exclude is None else exclude
        bare, r, cps = replace(c, genes=[]), self.r, self.cps
        ranking = r.score(bare, exclude)
        s0 = self.combined(c, exclude, genes=False)
        order, cal = self.ids(s0), calibrated(s0)
        near = self.library.nearest(trusted(bare))
        pos = {d: i for i, d in enumerate(order, 1)}
        tum = set(cps.tumours(c))
        sure = r.reliability(c)
        flag = self.referral(c, exclude)
        rel, rules, whole, marks = flag.pop("relatives"), flag["rules"], flag["patient_rules"], flag["markers"]
        alone = tumour_guidelines(r, trusted(c))  # tumours that warrant germline testing on their own (hoofbeats)
        flag["tumour_rules"] = alone
        flag["refer"] = flag["refer"] or bool(alone)
        extra = ({g for x in rules + whole for g in x["genes"]} | {g for m in marks for f in m["families"]
                                                                   for g in MARKER_GENES.get(f, [])}
                 | {g for x in alone for g in x["genes"]})

        def similar(d):
            return near.get(self.rc.d_index[d])

        def family(g):
            top = g["members"][0]
            return {"id": top, "name": r.db.names[top], "family": g["family"], "label": cps.label(g["members"]),
                    "rank": pos[top], "members": [{"id": d, "name": r.db.names[d], "rank": pos[d]} for d in g["members"][:6]],
                    "n_members": len(g["members"]), "genes": sorted(set().union(*(cps.genes(d) for d in g["members"]))),
                    # the same genes, the leading member's first (MEN1 before CDKN1B when MEN1 leads the family)
                    "genes_by_member": list(dict.fromkeys(x for d in g["members"] for x in sorted(cps.genes(d)))),
                    "top_genes": sorted(cps.genes(top)),
                    "spectrum": cps.spectrum(top, c, exclude), "similar": similar(top)}

        def checked(d):
            x = part4.explain(r, bare, d, exclude)
            return {"probability": float(cal[self.rc.d_index[d]]), "ranker_probability": float(ranking.probs[r.d_index[d]]),
                    "grounded": x["kept"], "removed": x["removed"]}
        groups = cps.grouped(order)
        out = {
            "case": c.case_id, "papers": c.papers,
            "meta": {k: v for k, v in c.meta.items() if k not in ("quotes", "words", "relatives", "markers", "text",
                                                                   "reliability",
                                                                   "genes_negative", "images") and v not in ([], "", None)},
            "genes": c.genes, "relatives": [dict(x, terms=[self.ont.name(t) for t in x["terms"]]) for x in rel],
            "truth": [{"id": t, "name": r.db.names.get(t, t), "rank": pos.get(t),
                       "own_paper_only": own_paper_only(r, c, t, exclude)} for t in c.truth],
            "present": [{"id": t, "term": self.ont.name(t), "tumour": t in tum, "reliability": sure.get(t, 1.0)}
                        for t in r.terms(c)],
            "absent": [{"id": t, "term": self.ont.name(t), "reliability": sure.get(t, 1.0)} for t in r.terms(c, absent=True)],
            "genes_negative": [g for g in c.meta.get("genes_negative") or [] if g not in c.genes],
            "flag": flag,
            "syndromes": [family(g) for g in groups[:5]],
            "syndromes_only": [family(g) for g in groups[:10]],
            "n_diseases": len(r.diseases), "n_syndromes": len(cps.diseases),
            "panel": sorted(set(cps.panel(order)) | extra), "panel_top_only": cps.panel(order, families=False),
            "combined": [{"id": d, "name": r.db.names[d], "cps": d in cps.diseases, "similar": similar(d), **checked(d)}
                         for d in order[:k]],
            "ranker": [{"id": d, "name": r.db.names[d], "probability": p, "cps": d in cps.diseases,
                        "evidence": r.evidence(bare, d, exclude), "grounded": part4.explain(r, bare, d, exclude)["kept"]}
                       for d, p in ranking.top(k)],
            "next_findings": [{"term": self.ont.name(t), "bits": b} for t, b in next_findings(r, ranking, bare, exclude)],
            # tests only for cancer predisposition syndromes (this app is for rare cancers), best-ranked first
            "next_tests": next_tests(bare, self.rc.diseases, cal, [d for d in order if d in cps.diseases][:k], exclude),
        }
        if c.genes:
            # the reported gene's diseases first, in score order (with_gene; the evaluation's "combined + gene")
            sg, hit = self.combined(c, exclude), self.rc.gene_vector(c.genes)
            after = self.ids(sg)
            out["after_gene"] = [{"id": d, "name": r.db.names[d]} for d in after[:5]]
            # the gene's best 3 cancer predisposition syndromes are also in the main list, so the follow-up can mark
            # the one the variant fits (this app is for cancer: other diseases of the gene are not added)
            have = {x["id"] for x in out["combined"]}
            out["combined"] += [{"id": d, "name": r.db.names[d], "cps": True, "similar": similar(d), "gene_added": True,
                                 **checked(d)} for d in [d for d in after[:int(hit.sum())]
                                                         if d in cps.diseases and d not in have][:3]]
        if c.truth:
            out["ranks"] = {kk: v for kk, v in self.ranks(c, exclude).items() if kk not in ("order", "share")}
            out["evaluable"] = any(r.db.annotations(t, exclude) for t in c.truth if t in r.db.names)
        return out


def text(a: dict) -> str:
    L = [f"Case {a['case']}" + (f" ({', '.join(a['papers'])})" if a["papers"] else "")]
    L += [f"  {k}: {v}" for k, v in a["meta"].items()
          if k not in ("path", "quotes", "family_findings", "uncertain_findings", "source")]
    for k, label in (("family_findings", "Family history from the note (scored as one relative of unknown degree)"), ("uncertain_findings", "Uncertain (not scored)")):
        if a["meta"].get(k):
            L.append(f"  {label}: " + "; ".join(a["meta"][k]))
    L.append("Findings: " + "; ".join(t["term"] + (" [tumour]" if t["tumour"] else "")
                                      + (f" [image, counted at {t['reliability']:.0%}]" if t.get("reliability", 1) < 1 else "")
                                      for t in a["present"]))
    if a["absent"]:
        L.append("Absent: " + "; ".join(t["term"] for t in a["absent"]))
    if a.get("relatives"):
        L.append("  Relatives (scored): " + "; ".join(
            f"{x['relative'] or 'relative'}" + (f" (degree {x['degree']})" if x["degree"] else " (degree unknown)")
            + ": " + ", ".join(x["terms"]) + (f" at {x['age']:g}" if x["age"] is not None else "") for x in a["relatives"]))
    f = a["flag"]
    tier = {"criteria": "REFER: a guideline criterion is met", "pattern": "CONSIDER GENETICS REVIEW: no criterion met, but "
            f"{f['share']:.0%} of the probability is on syndromes (at least {f.get('tier_threshold', 0):.0%})",
            "low": "LOW: no criterion met"}.get(f.get("tier"))
    L.append(f"\nCancer predisposition: {f['share']:.1%} of probability on syndromes; "
             + (tier or ("GERMLINE REVIEW SUGGESTED" if f["refer"] else "below the referral threshold") + f" ({f['threshold']:.1%})"))
    for x in f.get("rules", []):
        L.append(f"  Family history criterion met: {x['rule']}: {x['reason']} ({', '.join(x['genes'])})")
    if f.get("premm5"):
        L.append(f"  PREMM5 (Lynch): {f['premm5']['probability']:.1%}" + ("" if f["premm5"]["lynch_cancer"] else
                                                                       " (no Lynch-spectrum cancer, so not used)"))
    if f.get("yield"):
        y = f["yield"]
        L.append(f"  Expected germline testing yield: x{y['yield'] / y['prior']:.1f} that of unselected patients with cancer "
                 f"({y['prior']:.1%}), from {y['driver']}; as a rate {y['yield']:.1%}, a relative score that is not "
                 "calibrated on clinic patients (results/yield_calibration.md)")
    if f.get("age_evidence"):
        L.append("  Tumour type and age against published carrier risks: " + "; ".join(
            f"{x['gene']} {x['tumour'].lower()} x{x['lr']:.1f}" for x in f["age_evidence"][:6]))
    if f.get("pedigree_evidence"):
        L.append("  Family history under dominant inheritance (either parent's side): " + "; ".join(
            f"{x['gene']} x{x['lr']:.1f}" for x in f["pedigree_evidence"][:6]))
    for x in f.get("patient_rules", []):
        L.append(f"  Whole-patient criterion met: {x['rule']}: {x['reason']}" + (f" ({', '.join(x['genes'])})" if x["genes"] else ""))
    for m in f.get("markers", []):
        L.append(f"  Tumour result: {m['marker']} ({', '.join(m['families'])}; about {m['p']:.0%} germline in {m['context']}): "
                 f"\"{m['evidence']}\"")
    L.append("Germline genes to consider: " + (", ".join(a["panel"]) or "none"))
    L.append("\nLeading syndrome families (rank of the best entry in the full list; tumour types annotated in HPO, "
             "not lifetime risks):")
    for s in a["syndromes"]:
        L.append(f"  #{s['rank']} {s['label']} ({', '.join(s['genes']) or 'no gene'}): "
                 + "; ".join(f"{m['name']} #{m['rank']}" for m in s["members"])
                 + (f"; {s['n_members'] - len(s['members'])} more" if s["n_members"] > len(s["members"]) else ""))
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
    nt = a.get("next_tests") or {}
    if nt.get("separate"):
        L.append("\nTests that best tell the top diseases apart: " + "; ".join(x["test"] for x in nt["separate"]))
    if a.get("tests_entered"):
        L.append("\nTest results entered: " + "; ".join(f"{x['test']}: {x['result']}" for x in a["tests_entered"]))
    if a["next_findings"]:
        L.append("\nMost informative findings to check: " + "; ".join(f"{x['term']} ({x['bits']:.2f} bits)" for x in a["next_findings"]))
    if a.get("genes_negative"):
        L.append("\nGermline testing found no causal variant in: " + ", ".join(a["genes_negative"])
                 + " (their diseases counted 10x less likely; a negative result is uninformative unless a relative's "
                   "known variant was tested)")
    for x in a.get("followup_status") or []:
        if x["status"] != "not yet confirmed":
            L.append(f"\n{x['name']}: {x['status']} ({x['why']})")
    if "after_gene" in a:
        L.append(f"\nWith the reported gene ({', '.join(a['genes'])}): " + "; ".join(d["name"] for d in a["after_gene"][:3]))
    if "ranks" in a:
        L.append("\nTrue diagnosis " + ", ".join(t["name"] for t in a["truth"]) + ": "
                 + ", ".join(f"{k} #{v}" for k, v in a["ranks"].items() if v is not None)
                 + ("" if a["evaluable"] else " (not evaluable: known only from this patient's paper)"))
    return "\n".join(L)
