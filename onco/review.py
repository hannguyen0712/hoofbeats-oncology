from __future__ import annotations

# Analyses asked for in review, on the saved fresh results and one rescoring pass with the current code
# (python -m onco review). The headline fresh numbers are not changed: they stay those of the recorded run.

import json
import math
import re
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluate import table
from .notes import auc, paper_of

TARGETS = ("Li-Fraumeni", "Lynch", "HBOC")
RELATIVE = re.compile(r"\b(mother|father|parents?|sisters?|brothers?|siblings?|daughters?|sons?|aunts?|uncles?|cousins?|"
                      r"grand(?:mother|father|parents?|son|daughter|child(?:ren)?)|nieces?|nephews?|twins?|relatives?|"
                      r"family members?|family history)\b", re.I)
TUMOUR = re.compile(r"cancer|carcinoma|tumou?r|sarcoma|leuk(a)?emia|lymphoma|melanoma|neoplas|malignan|blastoma|glioma|"
                    r"polyp|adenoma|myeloma|mesothelioma|schwannoma|neurofibroma", re.I)
NONE = re.compile(r"\b(no|negative|unremarkable|non-?contributory|denied|without)\b[^.]{0,40}family history|family history"
                  r"[^.]{0,30}\b(unremarkable|negative|non-?contributory|was not|none)\b|no (known )?family", re.I)


def _bool(s):
    return s.astype(str).str.lower().eq("true")


def without_masked(text: str) -> str:
    # as the language-model baseline saw the note (scripts/llm_referral_onco.py)
    return " ".join(s for s in re.split(r"(?<=[.!?])\s+", text) if "[masked]" not in s)


def roc(pos, neg) -> tuple[np.ndarray, np.ndarray]:
    # specificity and sensitivity at every threshold, refer when score >= threshold
    pos, neg = np.sort(np.asarray(pos, float)), np.sort(np.asarray(neg, float))
    ts = np.unique(np.concatenate([pos, neg, [np.inf]]))[::-1]
    return np.searchsorted(neg, ts, "left") / len(neg), 1 - np.searchsorted(pos, ts, "left") / len(pos)


def sens_at(pos, neg, spec) -> float:
    # sensitivity at a given specificity, interpolated between the curve's points (random tie-breaking at a threshold)
    sp, se = roc(pos, neg)
    order = np.argsort(-sp, kind="stable")
    sp, se = sp[order], se[order]
    if spec >= sp[0]:
        return float(se[sp == sp[0]].max())
    i = np.searchsorted(-sp, -spec, side="right")
    lo, hi = sp[i], sp[i - 1]
    w = 0 if hi == lo else (hi - spec) / (hi - lo)
    return float(se[i - 1] + w * (se[i] - se[i - 1]))


def system_score(d: pd.DataFrame) -> np.ndarray:
    # the policy's own order: a criterion first, then the syndrome share (the tier 2 threshold is a cut on it)
    return np.where(d.tier.eq("criteria"), 2.0, 0.0) + d.share.fillna(0).values


def _cluster_draws(groups, n, seed):
    g = pd.Series(np.asarray(groups))
    keys = g.unique()
    idx = {k: np.flatnonzero(g.values == k) for k in keys}
    rng = np.random.default_rng(seed)
    for _ in range(n):
        yield np.concatenate([idx[k] for k in rng.choice(keys, len(keys))])


def paired_boot(pos_a, neg_a, pos_b, neg_b, pos_g, neg_g, stat, n=2000, seed=0) -> tuple[float, float]:
    # 95% interval of stat(a) - stat(b), resampling syndromes (positives) and papers (negatives), the same draws for both
    out = []
    for ip, ineg in zip(_cluster_draws(pos_g, n, seed), _cluster_draws(neg_g, n, seed + 1)):
        out.append(stat(pos_a[ip], neg_a[ineg]) - stat(pos_b[ip], neg_b[ineg]))
    return tuple(np.percentile(out, [2.5, 97.5]))


def operating_points(res: Path, half="fresh") -> dict:
    sysf = res / f"notes_{half}_cases.csv"
    llmf = sorted((res / "llm_referral").glob(f"notes_{half}_*.csv"))
    # the default 7B baseline without variants; other models and variants are reported by onco.numbers
    llmf = [f for f in llmf if f.stem.split("_", 2)[2] == "Qwen-Qwen2.5-7B-Instruct"]
    if not sysf.exists() or not llmf:
        return {}
    d = pd.read_csv(sysf).merge(pd.read_csv(llmf[0]), on=["case", "group", "label"])
    d = d[_bool(d.parsed)].copy()
    d["paper"] = d.case.map(paper_of)
    # the model's probability, with its yes/no as the tie-breaker (it said "refer" with a low probability at times)
    d["sys"], d["llm"] = system_score(d), d.llm_probability.fillna(0).values + 1e-3 * _bool(d.llm_refer)
    syn, oth = d[d.group == "syndrome"], d[d.group != "syndrome"]
    ps, ns, pl, nl = syn.sys.values, oth.sys.values, syn.llm.values, oth.llm.values
    t1_sens, t1_spec = syn.tier.eq("criteria").mean(), 1 - oth.tier.eq("criteria").mean()
    tb_sens, tb_spec = syn.tier.isin(["criteria", "pattern"]).mean(), 1 - oth.tier.isin(["criteria", "pattern"]).mean()
    llm_sens, llm_spec = _bool(syn.llm_refer).mean(), 1 - _bool(oth.llm_refer).mean()
    out = {"notes": len(d), "syndrome": len(syn), "other": len(oth),
           "auc system": auc(ps, ns), "auc model": auc(pl, nl),
           "auc diff CI": paired_boot(ps, ns, pl, nl, syn.label, oth.paper, auc),
           "tier1": (t1_sens, t1_spec), "tiers12": (tb_sens, tb_spec), "model": (llm_sens, llm_spec),
           "model sens at tier1 spec": sens_at(pl, nl, t1_spec), "model sens at tiers12 spec": sens_at(pl, nl, tb_spec),
           "system sens at model spec": sens_at(ps, ns, llm_spec),
           "model probability levels": int(len(np.unique(np.round(d.llm_probability.dropna(), 3))))}
    stat = lambda p, n, s=t1_spec: sens_at(p, n, s)
    out["tier1 minus model at tier1 spec CI"] = paired_boot(ps, ns, pl, nl, syn.label, oth.paper, stat)
    stat2 = lambda p, n, s=llm_spec: sens_at(p, n, s)
    out["system minus model at model spec CI"] = paired_boot(ps, ns, pl, nl, syn.label, oth.paper, stat2)
    # partial AUC above 80% specificity, normalised to 0-1
    def pauc(p, n, lo=0.8):
        grid = np.linspace(lo, 1.0, 41)
        return float(np.trapezoid([sens_at(p, n, s) for s in grid], grid) / (1 - lo))
    out["pauc80 system"], out["pauc80 model"] = pauc(ps, ns), pauc(pl, nl)
    return out


def false_positives(res: Path, half="fresh") -> dict:
    d = pd.read_csv(res / f"notes_{half}_cases.csv")
    o = d[d.group != "syndrome"].copy()
    for c in ("family_rules", "markers", "tumour_rules", "patient_rules"):
        o[c] = _bool(o[c])
    t1 = o[o.tier.eq("criteria")]
    return {"other": len(o), "tier1": len(t1), "tier2": int(o.tier.eq("pattern").sum()),
            "by group": {k: int(t1[k].sum()) for k in ("tumour_rules", "markers", "family_rules", "patient_rules")},
            "only one group": {k: int((t1[k] & (t1[["tumour_rules", "markers", "family_rules", "patient_rules"]].sum(1) == 1)).sum())
                               for k in ("tumour_rules", "markers", "family_rules", "patient_rules")}}


def tp53_inputs(res: Path) -> dict:
    src = res / "tp53_test_cases.csv"
    if not src.exists():
        return {}
    d = pd.read_csv(src)
    d["chompret"] = _bool(d.chompret)
    rel = d.relatives > 0
    return {"carriers": len(d), "no relative with cancer": float((~rel).mean()), "no age": float(d.first_age.isna().mean()),
            "chompret with relatives and age": float(d[rel & d.first_age.notna()].chompret.mean()),
            "chompret without relatives": float(d[~rel].chompret.mean()), "chompret": float(d.chompret.mean())}


def relative_screen(text: str) -> tuple[bool, bool, str]:
    # a sentence naming a relative and a tumour; a sentence denying a family history
    hits, denied = [], bool(NONE.search(text))
    for s in re.split(r"(?<=[.!?])\s+", text):
        if RELATIVE.search(s) and TUMOUR.search(s) and not NONE.search(s):
            hits.append(s.strip())
    return bool(hits), denied, " | ".join(hits)[:600]


def rescore(e, folder, half="fresh", obo="data/kb/hp.obo", log=print) -> pd.DataFrame:
    # the current code on the fresh notes, for analyses only (rule names, target families in the comparison reports,
    # the language model's input, the relative screen). It is not a held-out result: the code changed after the run
    from .notes import cases
    from .reader import case_from_text, _hoofbeats
    _hoofbeats()
    from hoofbeats import cancer_sets as cs
    alias = cs.alias_truth(e.r)
    rows = []
    for x, c in cases(e, folder, half, obo, log=log):
        ex = c.leak
        f = e.referral(c, ex)
        s1, s0 = e.combined(c, ex, genes=False), e.combined(c, ex, genes=False, evidence=False)
        o1, o0 = e.ids(s1), e.ids(s0)
        row = {"case": x["id"], "group": "syndrome" if x["label"] else "other tumour", "label": x["label"] or "",
               "tier": f["tier"], "share": f["share"],
               "family rules": "; ".join(r["rule"] for r in f["rules"]),
               "markers": "; ".join(m["marker"] for m in f["markers"]),
               "tumour rules": "; ".join(str(r.get("rule") or r.get("tumour") or "") for r in f.get("tumour_rules") or []),
               "patient rules": "; ".join(r["rule"] for r in f["patient_rules"]),
               "relatives": len(f["relatives"]),
               "reader relatives": "; ".join(
                   f"{x.get('relative') or 'relative'}: {', '.join(e.ont.name(t) for t in x['terms'])}"
                   + (f" (age {x['age']:g})" if isinstance(x.get("age"), (int, float)) else "") for x in f["relatives"])}
        for t in TARGETS:
            row[f"{t} family rank"] = e.cps.family_rank(o1, alias[t]) or math.inf
            row[f"{t} family rank without evidence"] = e.cps.family_rank(o0, alias[t]) or math.inf
        text = without_masked(c.meta["text"])
        c2 = case_from_text(text, x["id"], {k: v for k, v in c.meta.items() if k in ("age", "sex")}, obo=obo)
        c2.meta["text"] = text
        c2 = replace(c2, truth=c.truth, papers=c.papers)
        row["tier, masked sentences dropped"] = e.referral(c2, ex)["tier"]
        row["relative screen"], row["family history denied"], row["screen sentences"] = relative_screen(x["text"])
        rows.append(row)
    return pd.DataFrame(rows)


def _pct(v):
    return f"{100 * v:.1f}"


def rescored_summary(d: pd.DataFrame) -> dict:
    syn, oth = d[d.group == "syndrome"], d[d.group != "syndrome"]
    out = {}
    for name, col in (("current code", "tier"), ("masked sentences dropped", "tier, masked sentences dropped")):
        out[name] = {"tier1": (syn[col].eq("criteria").mean(), 1 - oth[col].eq("criteria").mean()),
                     "tiers12": (syn[col].isin(["criteria", "pattern"]).mean(), 1 - oth[col].isin(["criteria", "pattern"]).mean())}
    fp = oth[oth.tier.eq("criteria")]
    names = pd.Series([n.strip() for col in ("tumour rules", "markers", "family rules", "patient rules")
                       for v in fp[col].fillna("") for n in str(v).split(";") if n.strip()])
    out["false positive rules"] = names.value_counts().head(12).to_dict()
    out["false positives"] = len(fp)
    promo = {}
    for t in TARGETS:
        w, wo = oth[f"{t} family rank"], oth[f"{t} family rank without evidence"]
        promo[t] = {"top1 with": int((w <= 1).sum()), "top1 without": int((wo <= 1).sum()),
                    "top3 with": int((w <= 3).sum()), "top3 without": int((wo <= 3).sum()),
                    "moved into top3": int(((w <= 3) & (wo > 3)).sum()), "moved out of top3": int(((w > 3) & (wo <= 3)).sum())}
    out["target families in other reports"] = promo
    any_w = sum(oth[f"{t} family rank"] <= 1 for t in TARGETS) > 0
    any_wo = sum(oth[f"{t} family rank without evidence"] <= 1 for t in TARGETS) > 0
    out["any target first, with / without"] = (int(any_w.sum()), int(any_wo.sum()))
    return out


def screen_summary(saved: pd.DataFrame, d: pd.DataFrame) -> dict:
    m = saved.merge(d[["case", "relative screen", "family history denied"]], on="case")
    syn = m[m.group == "syndrome"]
    missed = syn[syn.tier.eq("low") & (syn.relatives == 0)]
    scr, den = _bool(missed["relative screen"]), _bool(missed["family history denied"])
    allm = m.copy()
    allm["found"], allm["screen"] = allm.relatives > 0, _bool(allm["relative screen"])
    return {"missed without relative": len(missed), "screen finds a relative with a tumour": int(scr.sum()),
            "family history denied": int((den & ~scr).sum()), "neither": int((~scr & ~den).sum()),
            "all notes: reader found / screen found": {
                "both": int((allm.found & allm.screen).sum()), "reader only": int((allm.found & ~allm.screen).sum()),
                "screen only": int((~allm.found & allm.screen).sum()), "neither": int((~allm.found & ~allm.screen).sum())}}


def annotation_sample(folder, saved: pd.DataFrame, d: pd.DataFrame, half="fresh", n=40, seed=0) -> pd.DataFrame:
    # notes for hand annotation of the relatives the reader found: 15 where it found relatives (precision), 15 missed
    # syndrome reports without a scorable relative and 10 other notes (recall). Annotators fill the two gold columns
    from .notes import records
    text = {x["id"]: x["text"] for x in records(folder, half)}
    m = saved.merge(d[["case", "reader relatives"]], on="case")
    found = m[m["reader relatives"].fillna("") != ""]
    missed = m[(m.group == "syndrome") & m.tier.eq("low") & (m.relatives == 0)]
    rest = m.drop(found.index.union(missed.index))
    k1, k2 = min(3 * n // 8, len(found)), min(3 * n // 8, len(missed))
    pick = pd.concat([found.sample(k1, random_state=seed), missed.sample(k2, random_state=seed),
                      rest.sample(n - k1 - k2, random_state=seed)])
    return pd.DataFrame({"case": pick.case, "missed syndrome report": pick.index.isin(missed.index),
                         "reader relatives": pick["reader relatives"].fillna(""), "text": pick.case.map(text),
                         "wrong (; separated, copied from reader relatives)": "",
                         "missed (; separated, relationship: finding)": "", "notes": ""})


def score_annotation(path) -> dict:
    # relative-level agreement once a note's gold columns are filled (write "none" when nothing is wrong or missed)
    a = pd.read_csv(path, keep_default_na=False)
    wcol, mcol = "wrong (; separated, copied from reader relatives)", "missed (; separated, relationship: finding)"
    a = a[(a[wcol] != "") | (a[mcol] != "")]
    split = lambda v: [x for x in str(v).split(";") if x.strip() and x.strip().lower() != "none"]
    found = sum(len(split(v)) for v in a["reader relatives"])
    wrong = sum(len(split(v)) for v in a[wcol])
    missed = sum(len(split(v)) for v in a[mcol])
    right = found - wrong
    return {"notes": len(a), "reader relatives": found, "correct": right, "wrong": wrong, "missed": missed,
            "precision": right / found if found else None, "recall": right / (right + missed) if right + missed else None,
            "missed syndrome reports with a missed relative":
                int(sum(bool(split(v)) for v, s in zip(a[mcol], a["missed syndrome report"]) if str(s) == "True"))}


def report(op, fp, tp, summ, scr) -> str:
    L = [f"# Analyses for the review ({pd.Timestamp.now():%Y-%m-%d})",
         "From the saved fresh results (notes_fresh_cases.csv and the language model's replies), plus one rescoring pass "
         "with the current code (review_fresh_cases.csv) for rule names, the target families in the other tumour "
         "reports, the language model's input and the relative screen. The recorded fresh numbers are unchanged."]
    if op:
        t1, tb, m = op["tier1"], op["tiers12"], op["model"]
        L += ["## System against the language model across operating points",
              table(["", "value"], [
                  ["AUC, system (criterion first, then syndrome share)", f"{op['auc system']:.3f}"],
                  ["AUC, language model probability", f"{op['auc model']:.3f}"],
                  ["AUC difference, 95% CI", f"{op['auc system'] - op['auc model']:+.3f} ({op['auc diff CI'][0]:+.3f} to {op['auc diff CI'][1]:+.3f})"],
                  ["partial AUC above 80% specificity, system / model", f"{op['pauc80 system']:.3f} / {op['pauc80 model']:.3f}"],
                  [f"tier 1: sensitivity at {_pct(t1[1])}% specificity", _pct(t1[0])],
                  ["model at the same specificity", f"{_pct(op['model sens at tier1 spec'])} (difference {100 * (t1[0] - op['model sens at tier1 spec']):+.1f}, {op['tier1 minus model at tier1 spec CI'][0] * 100:+.1f} to {op['tier1 minus model at tier1 spec CI'][1] * 100:+.1f})"],
                  [f"tiers 1 and 2: sensitivity at {_pct(tb[1])}% specificity", _pct(tb[0])],
                  ["model at the same specificity", _pct(op["model sens at tiers12 spec"])],
                  [f"model yes/no: sensitivity at {_pct(m[1])}% specificity", _pct(m[0])],
                  ["system at the same specificity", f"{_pct(op['system sens at model spec'])} (difference {100 * (op['system sens at model spec'] - m[0]):+.1f}, {op['system minus model at model spec CI'][0] * 100:+.1f} to {op['system minus model at model spec CI'][1] * 100:+.1f})"],
                  ["distinct probability values the model used", str(op["model probability levels"])]]),
              "Sensitivity at a fixed specificity is read from each ROC curve, interpolated between its points. "
              "Intervals: paired bootstrap, resampling syndromes and papers."]
    L += ["## False referrals in the other tumour reports (recorded run)",
          f"{fp['tier1']} of {fp['other']} other tumour reports met a criterion and {fp['tier2']} more reached tier 2.",
          table(["rule group", "met", "the only group met"], [[k, v, fp["only one group"][k]] for k, v in fp["by group"].items()])]
    if summ:
        L += ["## Rules behind false referrals (current code)",
              table(["rule", "other tumour reports"], [[k, v] for k, v in summ["false positive rules"].items()]),
              "## Tumour-age and pedigree terms in the other tumour reports (current code)",
              "These terms change the ranking only; the referral tier does not use them.",
              table(["family", "first with / without", "top 3 with / without", "into top 3", "out of top 3"],
                    [[t, f"{v['top1 with']} / {v['top1 without']}", f"{v['top3 with']} / {v['top3 without']}",
                      v["moved into top3"], v["moved out of top3"]] for t, v in summ["target families in other reports"].items()]),
              f"Any of the three first: {summ['any target first, with / without'][0]} with the terms, "
              f"{summ['any target first, with / without'][1]} without.",
              "## Current code and the language model's input (not held out)",
              table(["", "tier 1 sens / spec", "tiers 1 and 2 sens / spec"],
                    [[k, f"{_pct(v['tier1'][0])} / {_pct(v['tier1'][1])}", f"{_pct(v['tiers12'][0])} / {_pct(v['tiers12'][1])}"]
                     for k, v in summ.items() if k in ("current code", "masked sentences dropped")])]
    if scr:
        a = scr["all notes: reader found / screen found"]
        L += ["## Missed syndrome reports without a scorable relative",
              f"Of {scr['missed without relative']}, a keyword screen (a sentence naming a relative and a tumour) found "
              f"{scr['screen finds a relative with a tumour']}; {scr['family history denied']} more deny a family history "
              f"and {scr['neither']} mention neither. All notes: reader and screen both {a['both']}, reader only "
              f"{a['reader only']}, screen only {a['screen only']}, neither {a['neither']}. The screen over-counts "
              "(any relative and tumour word in one sentence); results/reader_annotation.csv holds notes for hand checking."]
    if tp:
        L += ["## TP53 carriers and the Chompret criteria (recorded run)",
              f"{_pct(tp['no relative with cancer'])}% of {tp['carriers']} carriers have no relative with a recorded cancer "
              f"and {_pct(tp['no age'])}% no age at diagnosis. Chompret was met by {_pct(tp['chompret with relatives and age'])}% "
              f"of carriers with both and {_pct(tp['chompret without relatives'])}% of those without a relative."]
    return "\n\n".join(L) + "\n"


def run(e, folder, out="results", half="fresh", log=print) -> dict:
    res = Path(out)
    op, fp, tp = operating_points(res, half), false_positives(res, half), tp53_inputs(res)
    summ, scr = {}, {}
    if e is not None and folder:
        d = rescore(e, folder, half, log=log)
        d.to_csv(res / f"review_{half}_cases.csv", index=False)
        saved = pd.read_csv(res / f"notes_{half}_cases.csv")
        summ, scr = rescored_summary(d), screen_summary(saved, d)
        annotation_sample(folder, saved, d, half).to_csv(res / "reader_annotation.csv", index=False)
    elif (res / f"review_{half}_cases.csv").exists():
        d = pd.read_csv(res / f"review_{half}_cases.csv")
        summ, scr = rescored_summary(d), screen_summary(pd.read_csv(res / f"notes_{half}_cases.csv"), d)
    md = report(op, fp, tp, summ, scr)
    (res / "review.md").write_text(md)
    js = {"operating points": op, "false positives": fp, "tp53": tp, "rescored": summ, "screen": scr}
    (res / "review.json").write_text(json.dumps(js, indent=1, default=lambda v: v.tolist() if hasattr(v, "tolist") else str(v)))
    log(md)
    return js
