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
            "premm5": f["premm5"]["probability"] if f["premm5"] else math.nan, "relatives": len(f["relatives"]),
            "yield": f["yield"]["yield"] if f["yield"] else math.nan, "share": f["share"]}


def cases(e, folder, half, obo, limit=None, log=print):
    from .reader import _hoofbeats
    _hoofbeats()
    from hoofbeats import cancer_sets as cs
    truth = cs.alias_truth(e.r)
    for i, x in enumerate(records(folder, half)):
        if limit and i >= limit:
            break
        if x["label"] and cs.label(x, truth) != x["label"]:
            continue
        if i % 200 == 0:
            log(f"[notes] {i}")
        yield x, note_case(e, x, cs, obo)


GRID = [0.0, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0]
TARGETS = ("Li-Fraumeni", "Lynch", "HBOC")


def tune(e, folder, names: list[str], half="dev", obo="data/kb/hp.obo", limit=None, log=print) -> tuple[pd.DataFrame, dict]:
    # every combination of weights for the named evidence on the syndrome notes; weights are chosen on dev only
    if half != "dev":
        raise SystemExit("weights are tuned on the dev half only")
    keep = []
    for x, c in cases(e, folder, half, obo, limit, log):
        if not x["label"]:
            continue
        g = np.array([d in c.truth for d in e.rc.diseases])
        ev = e.evidence(c)
        keep.append((x["label"], g, e.combined(c, c.leak, genes=False, evidence=False), [ev[n] for n in names], c.truth))
    rows = []
    grid = np.array(np.meshgrid(*[GRID] * len(names))).T.reshape(-1, len(names))
    for w in grid:
        ranks, fams = [], []
        for label, g, base, vecs, truth in keep:
            s0 = base + sum(wi * v for wi, v in zip(w, vecs))
            ranks.append(int((s0[~g] >= s0[g].max()).sum()) + 1)
            fams.append(e.cps.family_rank(e.ids(s0), truth) or math.inf)
        ranks, fams = np.array(ranks), np.array(fams, float)
        target = np.array([k[0] in TARGETS for k in keep])
        rows.append({**{n: wi for n, wi in zip(names, w)}, "notes": len(ranks), "Top-10 %": 100 * (ranks <= 10).mean(),
                     "family Top-1 %": 100 * (fams <= 1).mean(), "family Top-3 %": 100 * (fams <= 3).mean(),
                     "family MRR": (1 / fams).mean(),
                     "LFS/Lynch/HBOC family Top-3 %": 100 * (fams[target] <= 3).mean(),
                     "other syndromes family MRR": (1 / fams[~target]).mean()})
    df = pd.DataFrame(rows).round(3)
    best = df.sort_values(["family MRR", "Top-10 %"], ascending=False).iloc[0]
    return df, {n: float(best[n]) for n in names}


def run(e, folder, half="dev", out="results", obo="data/kb/hp.obo", limit=None, log=print) -> pd.DataFrame:
    if half == "test":
        raise SystemExit("the notes test half was read once in the parent repo; changes made here need a new locked test set")
    rows = []
    for x, c in cases(e, folder, half, obo, limit, log):
        rows.append({"case": x["id"], "group": "syndrome" if x["label"] else "other tumour", "label": x["label"] or "",
                     **score(e, c)})
    df = pd.DataFrame(rows)
    Path(out).mkdir(parents=True, exist_ok=True)
    df.to_csv(Path(out, f"notes_{half}_cases.csv"), index=False)
    md = report(df, half)
    Path(out, f"notes_{half}.md").write_text(md + "\n")
    log(md)
    return df


def auc(pos, neg) -> float:
    pos, neg = np.asarray(list(pos), float), np.asarray(list(neg), float)
    if not len(pos) or not len(neg):
        return math.nan
    order = np.argsort(np.concatenate([pos, neg]), kind="mergesort")
    ranks = np.empty(len(order))
    vals = np.concatenate([pos, neg])[order]
    i = 0
    while i < len(vals):
        j = i
        while j + 1 < len(vals) and vals[j + 1] == vals[i]:
            j += 1
        ranks[order[i:j + 1]] = (i + j) / 2 + 1
        i = j + 1
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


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
    ranked = [["probability share on syndromes", auc(syn.share, oth.share)],
              ["expected testing yield", auc(syn["yield"].dropna(), oth["yield"].dropna())],
              ["PREMM5 (Lynch, Muir-Torre, CMMRD notes against other tumour notes)",
               auc(syn[syn.label.isin(["Lynch", "Muir-Torre", "CMMRD"])].premm5.dropna(), oth.premm5.dropna())]]
    return "\n\n".join([
        f"# Case-report notes ({half} half)",
        "Masked case-report notes from the parent repo (data/cancer_sets: PMC-Patients, MultiCaRe), read by the hoofbeats "
        "rules reader; each note's own paper is removed from the knowledge base. A hit is any disease of the syndrome the "
        "title names. Referral: the flag (probability share, family criteria, tumour results, whole-patient criteria).",
        table(["", "notes", "Top-10 %", "family Top-1 %", "family Top-3 %", "family Top-10 %", "referred %"], rows),
        "## Separating syndrome notes from other tumour notes (AUC)",
        table(["score", "AUC"], [[n, f"{v:.2f}"] for n, v in ranked]),
        "## By syndrome",
        table(["syndrome", "notes", "Top-10 %", "family Top-1 %", "family Top-3 %", "referred %"], by_rows)])
