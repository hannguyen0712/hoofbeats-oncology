from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluate import table
from .notes import half_of
from .ranker import Case

SUBSETS = [("all carriers", lambda d: d.index == d.index), ("probands", lambda d: d.proband),
           ("one tumour", lambda d: d.n_tumours == 1), ("two or more tumours", lambda d: d.n_tumours >= 2),
           ("first tumour before 18", lambda d: d.first_age < 18), ("with relatives' cancers", lambda d: d.relatives > 0)]
SETTINGS = [("without the evidence", {"tumour_age": 0.0, "pedigree": 0.0}), ("tumour and age only", {"pedigree": 0.0}),
            ("pedigree only", {"tumour_age": 0.0}), ("both (current weights)", {})]


def carriers(e, csv, half: str, log=print):
    from .reader import _hoofbeats
    _hoofbeats()
    from hoofbeats import cancer_sets as cs
    lfs = cs.alias_truth(e.r)["Li-Fraumeni"]
    for x in cs.load_tp53(csv, log=log):
        if half != "all" and half_of(x["family"]) != half:
            continue
        c0 = x["case"]
        rel = [{"relative": r.get("relative", ""), "degree": r["degree"], "sibling": r["sibling"], "terms": r["terms"],
                "age": r["age"], "sex": r.get("sex", "")} for r in x["relatives"]]
        age = c0.meta.get("age")
        meta = {"age": f"{age:g}" if age is not None else "", "sex": c0.meta.get("sex") or "", "relatives": rel, "text": ""}
        c = Case(c0.case_id, [f.hpo_id for f in c0.findings], truth=lfs, papers=list(c0.source_pmids), meta=meta)
        yield x, c


def run(e, csv, half="test", out="results", log=print) -> pd.DataFrame:
    rows, saved = [], dict(e.weights)
    for i, (x, c) in enumerate(carriers(e, csv, half, log)):
        ex = c.leak
        row = {"case": c.case_id, "family": x["family"], "proband": x["proband"], "n_tumours": len(x["tumours"]),
               "first_age": min((t["age"] for t in x["tumours"] if t["age"] is not None), default=math.nan),
               "relatives": sum(bool(r["terms"]) for r in c.meta["relatives"])}
        for name, w in SETTINGS:
            e.weights = {**saved, **w}
            order = e.ids(e.combined(c, ex, genes=False))
            row[name] = e.cps.family_rank(order, c.truth) or math.inf
        e.weights = saved
        f = e.referral(c, ex)
        row.update(chompret=any(r["rule"].startswith("Chompret") for r in f["rules"] + f["patient_rules"]), refer=f["refer"],
                   whole=bool(f["patient_rules"]), yield_=f["yield"]["yield"] if f["yield"] else math.nan,
                   tp53_lr=next((g["lr"] for g in f.get("age_evidence", []) if g["gene"] == "TP53"), math.nan))
        rows.append(row)
        if i % 200 == 0:
            log(f"[tp53] {i}")
    df = pd.DataFrame(rows)
    Path(out).mkdir(parents=True, exist_ok=True)
    df.to_csv(Path(out, f"tp53_{half}_cases.csv"), index=False)
    md = report(df, half)
    Path(out, f"tp53_{half}.md").write_text(md + "\n")
    log(md)
    return df


def report(df, half) -> str:
    pct = lambda v: f"{100 * v.mean():.1f}" if len(v) else "-"
    rank_rows, ref_rows = [], []
    for name, keep in SUBSETS:
        s = df[keep(df)]
        if not len(s):
            continue
        rank_rows.append([name, len(s)] + [f"{pct(s[n] <= 1)} / {pct(s[n] <= 3)} / {pct(s[n] <= 10)}" for n, _ in SETTINGS])
        ref_rows.append([name, len(s), pct(s.chompret), pct(s.whole), pct(s.refer), f"{100 * np.nanmedian(s.yield_):.0f}",
                         pct(s.yield_ >= 0.2)])
    return "\n\n".join([
        f"# NCI TP53 database carriers ({half} families)",
        "Every carrier with a tumour, from their tumours, ages and relatives' cancers. Li-Fraumeni counts as found when "
        "its syndrome family (the Li-Fraumeni entry and the TP53 tumour entries) is ranked first / in the top 3 / top 10. "
        "The family weight in the ranker was tuned on the dev families in the parent repo and tested once on the test "
        "families; the tumour-age and pedigree evidence was tuned on case-report notes, not on this database.",
        table(["carriers", "n"] + [f"{n}: Top-1 / 3 / 10 %" for n, _ in SETTINGS], rank_rows),
        "## Referral",
        table(["carriers", "n", "Chompret met %", "whole-patient criteria %", "referred %", "median expected yield %",
               "yield >= 20% %"], ref_rows)])
