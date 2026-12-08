from __future__ import annotations

import hashlib
import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluate import table


def half_of(paper) -> str:
    # the parent repo's split of the case-report notes by paper (eval_cancer_sets._half)
    return "dev" if int(hashlib.md5(str(paper).encode()).hexdigest(), 16) % 2 == 0 else "test"


def records(folder, half: str):
    seen = {}
    for f in ("pmc_selected.jsonl", "multicare_selected.jsonl"):
        path = Path(folder, f)
        if not path.exists():
            continue
        for line in path.read_text().splitlines():
            if not line.strip():
                continue
            x = json.loads(line)
            k = x.get("paper") or x["id"]
            if seen.setdefault(k, x["source"]) == x["source"] and half_of(k) == half:
                yield x


def note_case(e, x, cs, obo):
    from .reader import case_from_text
    meta = {k: x[k] for k in ("age", "sex") if x.get(k) not in (None, "")}
    if "age" in meta:
        meta["age"] = f"{meta['age']:g}" if isinstance(meta["age"], (int, float)) else str(meta["age"])
    c = case_from_text(cs.mask(x["text"]), x["id"], meta, obo=obo)
    c.meta["text"] = cs.mask(x["text"])
    return replace(c, truth=list(x["truth"]), papers=[f"PMID:{x['pmid']}"] if x.get("pmid") else [])


def score(e, c) -> dict:
    ex = c.leak
    f = e.referral(c, ex)
    s0 = e.combined(c, ex, genes=False)
    order = e.ids(s0)
    g = np.array([d in c.truth for d in e.rc.diseases])
    rank = int((s0[~g] >= s0[g].max()).sum()) + 1 if g.any() else math.nan
    fam = e.cps.family_rank(order, c.truth) if c.truth else None
    return {"rank": rank, "family_rank": fam if fam is not None else math.nan, "refer": f["refer"],
            "share_flag": f["share"] >= f["threshold"], "patient_rules": bool(f["patient_rules"]),
            "premm5": f["premm5"]["probability"] if f["premm5"] else math.nan, "relatives": len(f["relatives"])}


def run(e, folder, half="dev", out="results", obo="data/kb/hp.obo", limit=None, log=print) -> pd.DataFrame:
    if half == "test":
        raise SystemExit("the notes test half was read once in the parent repo; changes made here need a new locked test set")
    from .reader import _hoofbeats
    _hoofbeats()
    from hoofbeats import cancer_sets as cs
    truth = cs.alias_truth(e.r)
    rows = []
    for i, x in enumerate(records(folder, half)):
        if limit and i >= limit:
            break
        if x["label"] and cs.label(x, truth) != x["label"]:
            continue
        c = note_case(e, x, cs, obo)
        rows.append({"case": x["id"], "group": "syndrome" if x["label"] else "other tumour", "label": x["label"] or "",
                     **score(e, c)})
        if i % 200 == 0:
            log(f"[notes] {i}")
    df = pd.DataFrame(rows)
    Path(out).mkdir(parents=True, exist_ok=True)
    df.to_csv(Path(out, f"notes_{half}_cases.csv"), index=False)
    md = report(df, half)
    Path(out, f"notes_{half}.md").write_text(md + "\n")
    log(md)
    return df


def report(df, half) -> str:
    syn, oth = df[df.group == "syndrome"], df[df.group == "other tumour"]
    pct = lambda v: f"{100 * v.mean():.1f}" if len(v) else "-"
    rows = [["syndrome notes", len(syn), pct(syn["rank"] <= 10), pct(syn.family_rank <= 1), pct(syn.family_rank <= 3),
             pct(syn.family_rank <= 10), pct(syn.refer)],
            ["other tumour notes", len(oth), "-", "-", "-", "-", pct(oth.refer)]]
    by = (syn.assign(top10=syn["rank"] <= 10, fam1=syn.family_rank <= 1, fam3=syn.family_rank <= 3, refer=syn.refer)
          .groupby("label").agg(notes=("case", "size"), top10=("top10", "mean"), fam1=("fam1", "mean"),
                                fam3=("fam3", "mean"), refer=("refer", "mean")).sort_values("notes", ascending=False))
    by_rows = [[k, int(r.notes)] + [f"{100 * r[c]:.0f}" for c in ("top10", "fam1", "fam3", "refer")] for k, r in by.iterrows()]
    return "\n\n".join([
        f"# Case-report notes ({half} half)",
        "Masked case-report notes from the parent repo (data/cancer_sets: PMC-Patients, MultiCaRe), read by the hoofbeats "
        "rules reader; each note's own paper is removed from the knowledge base. A hit is any disease of the syndrome the "
        "title names. Referral: the flag (probability share, family criteria, tumour results, whole-patient criteria).",
        table(["", "notes", "Top-10 %", "family Top-1 %", "family Top-3 %", "family Top-10 %", "referred %"], rows),
        "## By syndrome",
        table(["syndrome", "notes", "Top-10 %", "family Top-1 %", "family Top-3 %", "referred %"], by_rows)])
