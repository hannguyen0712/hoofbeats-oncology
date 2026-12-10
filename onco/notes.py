from __future__ import annotations

import hashlib
import json
import math
import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluate import table


def half_of(paper) -> str:
    # the parent repo's split of the case-report notes by paper (eval_cancer_sets._half)
    return "dev" if int(hashlib.md5(str(paper).encode()).hexdigest(), 16) % 2 == 0 else "test"


FILES = ("pmc_selected.jsonl", "multicare_selected.jsonl")
FRESH = ("pmc_fresh.jsonl", "multicare_fresh.jsonl")


def fresh_files(half: str) -> tuple[str, str]:
    # "fresh" -> the first fresh set; "fresh2", "fresh3" ... -> later ones (eval_cancer_sets.py filter --fresh --tag fresh2)
    return (f"pmc_{half}.jsonl", f"multicare_{half}.jsonl")


def records(folder, half: str):
    # dev / test: the parent repo's selected notes split by paper; fresh: every note in the *_fresh.jsonl files
    seen = {}
    for f in fresh_files(half) if half.startswith("fresh") else FILES:
        path = Path(folder, f)
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            x = json.loads(line)
            k = x.get("paper") or x["id"]
            if seen.setdefault(k, x["source"]) == x["source"] and (half.startswith("fresh") or half_of(k) == half):
                yield x


def note_case(e, x, cs, obo):
    from .reader import case_from_text
    meta = {k: x[k] for k in ("age", "sex") if x.get(k) not in (None, "")}
    if "age" in meta:
        meta["age"] = f"{meta['age']:g}" if isinstance(meta["age"], (int, float)) else str(meta["age"])
    c = case_from_text(cs.mask(x["text"]), x["id"], meta, obo=obo)
    c.meta["text"] = cs.mask(x["text"])
    c.meta["cues"] = cs.cues(x["text"])
    return replace(c, truth=list(x["truth"]), papers=[f"PMID:{x['pmid']}"] if x.get("pmid") else [])


def _ranks(e, s0, truth) -> tuple[float, float]:
    g = np.array([d in truth for d in e.rc.diseases])
    if not g.any():
        return math.nan, math.nan
    fam = e.cps.family_rank(e.ids(s0), truth)
    return int((s0[~g] >= s0[g].max()).sum()) + 1, fam if fam is not None else math.inf


def score(e, c) -> dict:
    ex = c.leak
    f = e.referral(c, ex)
    rank, fam = _ranks(e, e.combined(c, ex, genes=False), c.truth)
    rank0, fam0 = _ranks(e, e.combined(c, ex, genes=False, evidence=False), c.truth)
    return {"rank": rank, "family_rank": fam, "rank_without_evidence": rank0, "family_rank_without_evidence": fam0,
            "family_rules": bool(f["rules"]), "markers": bool(f["markers"]), "tumour_rules": bool(f.get("tumour_rules")),
            "tier": f.get("tier", ""), "refer": f["refer"],
            "share_flag": f["share"] >= f["threshold"], "patient_rules": bool(f["patient_rules"]),
            "premm5": f["premm5"]["probability"] if f["premm5"] else math.nan, "relatives": len(f["relatives"]),
            "yield": f["yield"]["yield"] if f["yield"] else math.nan, "share": f["share"],
            "rule_names": "; ".join(w["rule"] for w in f["patient_rules"])}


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


def run(e, folder, half="dev", out="results", obo="data/kb/hp.obo", limit=None, log=print, again=False) -> pd.DataFrame:
    if half == "test":
        raise SystemExit("the notes test half was read once in the parent repo; build a fresh set (eval_cancer_sets.py "
                         "filter --fresh) and run --half fresh once")
    if half.startswith("fresh"):
        if not any(Path(folder, f).exists() for f in fresh_files(half)):
            raise SystemExit(f"no {' or '.join(fresh_files(half))} in {folder}: run eval_cancer_sets.py filter <source> "
                             f"<path> --fresh --tag {half}")
        guard = Path(out, f"notes_{half}_started.json")
        if guard.exists() and not again:
            raise SystemExit(f"the {half} set was already run ({guard}); it is a one-time test. --again reruns it and "
                             "records the rerun")
        Path(out).mkdir(parents=True, exist_ok=True)
        runs = json.loads(guard.read_text(encoding="utf-8"))["runs"] if guard.exists() else []
        guard.write_text(json.dumps({"runs": runs + [{"time": pd.Timestamp.now().isoformat(timespec="minutes"),
                                                      "weights": e.weights}]}, indent=1))
    rows = []
    for x, c in cases(e, folder, half, obo, limit, log):
        rows.append({"case": x["id"], "group": "syndrome" if x["label"] else "other tumour", "label": x["label"] or "",
                     **score(e, c), "cues": "; ".join(c.meta.get("cues", []))})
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


def paper_of(case: str) -> str:
    # "pmcp:8021328-1" and "mc:PMC123_01" -> the paper, for intervals over papers
    return re.sub(r"[-_]\d+$", "", str(case))


def _boot(values, groups, n=2000, seed=0):
    # 95% interval of a mean, resampling whole groups (syndromes or papers)
    g = pd.Series(np.asarray(values, float)).groupby(np.asarray(groups))
    sums, counts = g.sum().values, g.count().values
    idx = np.random.default_rng(seed).integers(0, len(sums), (n, len(sums)))
    return np.percentile(sums[idx].sum(1) / counts[idx].sum(1), [2.5, 97.5])


DIAGNOSTIC_RULES = ("NF1:", "Tuberous sclerosis:", "NF2-related", "Birt-Hogg-Dube:", "HLRCC:", "Gorlin:", "Carney complex:",
                    "Ataxia-telangiectasia:", "Dyskeratosis congenita:", "Hereditary diffuse gastric cancer:", "Juvenile polyposis:")


def ablation(df) -> list[list[str]]:
    # referral signals added one at a time: published tumour and family rules first, then this repo's criteria, then tier 2
    d = df.assign(paper=df.case.map(paper_of), **{c: df[c].astype(str).str.lower().eq("true")
                                                  for c in ("tumour_rules", "markers", "family_rules", "patient_rules", "refer")})
    names = d.get("rule_names", pd.Series("", index=d.index)).fillna("").astype(str)
    has = lambda pick: names.map(lambda v: any(pick(x) for x in v.split("; ") if x))
    premm5 = has(lambda x: x.startswith("PREMM5"))
    diag = has(lambda x: x.startswith(DIAGNOSTIC_RULES))
    other = d.patient_rules & ~(names.map(lambda v: all(x.startswith(("PREMM5",) + DIAGNOSTIC_RULES) for x in v.split("; ") if x)))
    steps, m = [], d.tumour_rules
    steps.append(("tumour testing guidelines (tumour type and age alone; Revised Bethesda)", m.copy()))
    m = m | d.markers
    steps.append(("+ tumour results (MMR deficiency, SDHB, SMARCB1/SMARCA4 loss, DICER1)", m.copy()))
    m = m | d.family_rules
    steps.append(("+ family history criteria = published guideline rules", m.copy()))
    if "rule_names" in d:
        m = m | other
        steps.append(("+ several primaries, tumour pairs, polyp counts, childhood checklist", m.copy()))
        m = m | diag
        steps.append(("+ syndrome diagnostic criteria (NF1, TSC, NF2, BHD, HLRCC, Gorlin, Carney, A-T, DC, HDGC, JPS)", m.copy()))
        m = m | premm5
        steps.append(("+ PREMM5 = tier 1", m.copy()))
    else:
        m = d.tier.eq("criteria")
        steps.append(("+ whole-patient criteria and PREMM5 = tier 1", m.copy()))
    steps.append(("+ tier 2: 85% or more of the probability on syndromes", d.refer))
    steps.append(("reference: probability share on syndromes >= 1.4%", d.share_flag.astype(str).str.lower().eq("true")))
    syn, oth = d.group == "syndrome", d.group != "syndrome"
    rows = []
    for name, m in steps:
        s, o = d[syn].assign(m=m[syn]), d[oth].assign(m=m[oth])
        a, b = _boot(s.m, s.label), _boot(~o.m, o.paper)
        rows.append([name, f"{100 * s.m.mean():.1f} ({100 * a[0]:.1f} to {100 * a[1]:.1f})",
                     f"{100 * s.groupby('label').m.mean().mean():.1f}",
                     f"{100 * (1 - o.m.mean()):.1f} ({100 * b[0]:.1f} to {100 * b[1]:.1f})"])
    return rows


def ablation_section(df) -> list[str]:
    return ["## Referral, one signal at a time",
            "Cumulative. Sensitivity on syndrome notes (95% bootstrap over syndromes), its mean over syndromes (each "
            "syndrome counted once), and specificity on other tumour notes (95% bootstrap over papers).",
            table(["signals", "sensitivity % (95% CI)", "mean over syndromes %", "specificity % (95% CI)"], ablation(df))]


def cue_section(syn, oth) -> list[str]:
    # syndrome notes that say no more than the masked note shows: no leftover abbreviation, inheritance wording or test result
    if "cues" not in syn:
        return []
    has = lambda d: d.cues.fillna("").astype(str).str.len() > 0
    pct = lambda v: f"{100 * v.mean():.1f}" if len(v) else "-"
    rows = []
    for name, d in (("no cue (closest to an undiagnosed patient)", syn[~has(syn)]), ("a cue", syn[has(syn)]), ("all", syn)):
        rows.append([name, len(d), pct(d.tier == "criteria"), pct(d.refer.astype(bool)), pct(d.family_rank <= 1),
                     pct(d.family_rank <= 3)])
    return ["## Syndrome notes that already reveal the diagnosis",
            f"A cue is a syndrome abbreviation or eponym, inheritance wording or a genetic test result in the note "
            f"(hoofbeats/cancer_sets.cues). {pct(has(syn))}% of syndrome notes and {pct(has(oth))}% of other tumour notes "
            "have one. Notes with a cue describe a known diagnosis, usually more fully, so the no-cue row is the better "
            "estimate for an undiagnosed patient.",
            table(["syndrome notes", "notes", "tier 1 %", "tiers 1 and 2 %", "family Top-1 %", "family Top-3 %"], rows)]


def report(df, half) -> str:
    pct = lambda v: f"{100 * v.mean():.1f}" if len(v) else "-"
    df = df.assign(**{c: df[c].astype(bool) for c in ("share_flag", "family_rules", "markers", "tumour_rules", "patient_rules", "refer")})
    syn, oth = df[df.group == "syndrome"], df[df.group == "other tumour"]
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
    both = lambda col: f"{100 * (syn[col] <= 1).mean():.1f} / {100 * (syn[col] <= 3).mean():.1f} / {100 * (syn[col] <= 10).mean():.1f}"
    ablation = [["combined ranking, no tumour-age or pedigree evidence", both("family_rank_without_evidence"),
                 f"{100 * (syn.rank_without_evidence <= 10).mean():.1f}"],
                ["with the evidence (current weights)", both("family_rank"), f"{100 * (syn['rank'] <= 10).mean():.1f}"]]
    tgt = syn[syn.label.isin(["Li-Fraumeni", "Lynch", "HBOC"])]
    if len(tgt):
        ablation += [["Li-Fraumeni, Lynch, HBOC notes only: without", f"{100 * (tgt.family_rank_without_evidence <= 1).mean():.1f} / "
                      f"{100 * (tgt.family_rank_without_evidence <= 3).mean():.1f} / -", "-"],
                     ["Li-Fraumeni, Lynch, HBOC notes only: with", f"{100 * (tgt.family_rank <= 1).mean():.1f} / "
                      f"{100 * (tgt.family_rank <= 3).mean():.1f} / -", "-"]]
    sens = lambda m: f"{100 * m[df.group == 'syndrome'].mean():.1f}"
    spec = lambda m: f"{100 * (1 - m[df.group == 'other tumour'].mean()):.1f}"
    signals = [("probability share on syndromes >= 1.4% (the earlier flag)", df.share_flag),
               ("family history criteria", df.family_rules), ("tumour result", df.markers),
               ("tumour testing guidelines (germline_tumours.tsv, Revised Bethesda)", df.tumour_rules),
               ("whole-patient criteria (incl. PREMM5)", df.patient_rules),
               ("tier 1: any criterion (refer)", df.tier == "criteria"),
               ("tiers 1 and 2: a criterion, or a high share (refer or consider)", df.refer)] + [
              (f"expected yield >= {t:.0%}", df["yield"].fillna(0) >= t) for t in (0.15, 0.2, 0.3, 0.5)]
    referral = [[n, sens(m), spec(m)] for n, m in signals]
    return "\n\n".join([
        f"# Case-report notes ({half})",
        (f"A fresh set ({half}): papers never used before, selected by eval_cancer_sets.py filter --fresh; run once. "
         if half.startswith("fresh") else "") +
        "Masked case-report notes from the parent repo (data/cancer_sets: PMC-Patients, MultiCaRe), read by the hoofbeats "
        "rules reader; each note's own paper is removed from the knowledge base. A hit is any disease of the syndrome the "
        "title names. Referral: tier 1, a guideline criterion (family history, tumour result, tumour testing guideline, whole-patient); tier 2, no criterion but a high probability share on syndromes.",
        table(["", "notes", "Top-10 %", "family Top-1 %", "family Top-3 %", "family Top-10 %", "referred %"], rows),
        "## Ranking: with and without the tumour-age and pedigree evidence",
        table(["", "family Top-1 / Top-3 / Top-10 %", "Top-10 %"], ablation),
        "## Referral: syndrome notes referred (sensitivity) and other tumour notes not referred (specificity)",
        table(["signal", "sensitivity %", "specificity %"], referral),
        "Other tumour notes name no syndrome or predisposition gene, but some of those patients may carry one, so "
        "specificity is a lower bound.",
        *ablation_section(df),
        *cue_section(syn, oth),
        "## Separating syndrome notes from other tumour notes (AUC)",
        table(["score", "AUC"], [[n, f"{v:.2f}"] for n, v in ranked]),
        "## By syndrome",
        table(["syndrome", "notes", "Top-10 %", "family Top-1 %", "family Top-3 %", "referred %"], by_rows)])
