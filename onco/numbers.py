from __future__ import annotations

import json
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd

from .evaluate import table
from .notes import _boot, auc, paper_of
from .tp53 import SUBSETS

# Every number quoted in the README and the paper, read from the saved results: results/numbers.md (with the file each
# comes from), numbers.json and numbers.tex (LaTeX macros, \hb<Key>). Nothing is scored again.

TIER1, BOTH = "referral, tier 1 (a criterion)", "referral, tiers 1 and 2"
TARGETS = ("Li-Fraumeni", "Lynch", "HBOC")
# syndromes usually diagnosed on examination, which case reports over-represent; results are also given without them
CLINICAL = ("NF1", "Tuberous sclerosis", "Gorlin")


class Numbers:
    def __init__(self):
        self.rows: dict[str, dict] = {}

    def add(self, key, value, what, source):
        self.rows[key] = {"value": value, "what": what, "source": str(source)}

    def __getitem__(self, key):
        return self.rows[key]["value"]

    def get(self, key, default="–"):
        return self.rows[key]["value"] if key in self.rows else default


def cap(half: str) -> str:
    # "fresh2" -> "FreshTwo", for keys that are also LaTeX macro names (letters only)
    h = re.sub(r"\d", lambda m: ["Zero", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine"][int(m.group())], half)
    return h[0].upper() + h[1:]


def _f(v, d=1):
    return "–" if v is None or (isinstance(v, float) and math.isnan(v)) else f"{v:.{d}f}"


def _ci(values, groups):
    v = np.asarray(values, float)
    if not len(v):
        return "–", "–"
    lo, hi = _boot(v, np.asarray(groups))
    return _f(100 * v.mean()), f"{100 * lo:.1f} to {100 * hi:.1f}"


def _bool(s):
    return s.astype(str).str.lower().eq("true")


def _mcnemar(a, b) -> tuple[int, int, float]:
    """Notes only a gets right, notes only b gets right, and the exact two-sided McNemar p-value."""
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    x, y = int((a & ~b).sum()), int((~a & b).sum())
    n = x + y
    p = min(1.0, 2 * sum(math.comb(n, k) for k in range(min(x, y) + 1)) / 2 ** n) if n else 1.0
    return x, y, p


def _boot_diff(a, b, groups, n=4000, seed=0) -> tuple[float, float]:
    """95% interval of mean(a) - mean(b) for paired values, resampling whole groups (syndromes or papers)."""
    df = pd.DataFrame({"a": np.asarray(a, float), "b": np.asarray(b, float), "g": np.asarray(groups)})
    g = df.groupby("g")
    sa, sb, cnt = g.a.sum().values, g.b.sum().values, g.a.count().values
    idx = np.random.default_rng(seed).integers(0, len(cnt), (n, len(cnt)))
    d = (sa[idx].sum(1) - sb[idx].sum(1)) / cnt[idx].sum(1)
    lo, hi = np.percentile(d, [2.5, 97.5])
    return 100 * lo, 100 * hi


def _p(p: float) -> str:
    return "<0.001" if p < 0.001 else f"{p:.3f}" if p < 0.01 else f"{p:.2f}"


def phenopacket(N: Numbers, res: Path):
    src = res / "evaluation.json"
    if not src.exists():
        return
    js = json.loads(src.read_text(encoding="utf-8"))
    for split in ("dev", "held"):
        ref = js.get(f"{split} referral")
        if not ref:
            continue
        S = split.capitalize()
        for name, key in ((TIER1, "TierOne"), (BOTH, "TierBoth")):
            for m, short in (("sensitivity, CPS patients", "Sens"), ("specificity, other tumour patients", "Spec")):
                v = ref.get(f"{name}: {m}", "")
                N.add(f"pp{S}{key}{short}", v.split(" (")[0], f"Phenopacket Store {split}: {name}, {m}", src)
                N.add(f"pp{S}{key}{short}CI", v[v.find("(") + 1:-1] if "(" in v else "–", "95% interval of the above", src)
        for n in ("top", "families"):
            N.add(f"pp{S}Panel{n.capitalize()}", ref.get(f"causal gene in panel ({n})", "").split(" (")[0],
                  f"Phenopacket Store {split}: causal gene in the suggested genes ({n})", src)
        for grp, g in (("cps", "Cps"), ("cps + tumour", "CpsTumour"), ("other + tumour", "Other")):
            for r in js.get(f"{split} {grp}", []):
                m = {"ranker": "Ranker", "combined": "Combined", "ranker + gene": "RankerGene", "combined + gene": "CombinedGene",
                     "combined, rank among syndromes only": "AmongSyndromes",
                     "combined, rank among syndrome families": "AmongFamilies",
                     "ranker, rank among syndrome families": "RankerAmongFamilies"}[r[0]]
                N.add(f"pp{S}{g}{m}TopOne", r[1].split(" (")[0], f"Phenopacket Store {split}, {grp}: {r[0]}, Top-1 %", src)
                N.add(f"pp{S}{g}{m}TopTen", r[2].split(" (")[0], f"Phenopacket Store {split}, {grp}: {r[0]}, Top-10 %", src)
    rk = js.get("ranking")
    if rk:
        N.add("ppSyndromes", str(rk["syndromes"]), "cancer predisposition syndromes (CPS)", src)
        N.add("ppFamilies", str(rk["families"]), "syndrome families", src)
        N.add("ppRandomFamilyTopTen", _f(rk["random family Top-10"]), "family Top-10 % of a random order of the families", src)
    for split in ("dev", "held"):
        b = js.get(f"{split} cps + tumour by disease")
        if b:
            S = split.capitalize()
            (once_r, once_c), (wo_r, wo_c) = list(b["summary"].values())
            N.add(f"pp{S}CpsTumourOnceRanker", _f(once_r), f"Phenopacket {split}, CPS + tumour: ranker Top-1 %, each disease once", src)
            N.add(f"pp{S}CpsTumourOnceCombined", _f(once_c), "the same, combined", src)
            N.add(f"pp{S}CpsTumourLargestName", list(b["summary"])[1], f"Phenopacket {split}, CPS + tumour: largest disease", src)
            N.add(f"pp{S}CpsTumourWithoutLargestRanker", _f(wo_r), "ranker Top-1 % without the largest disease", src)
            N.add(f"pp{S}CpsTumourWithoutLargestCombined", _f(wo_c), "combined Top-1 % without the largest disease", src)
    c = js.get("control")
    if c:
        N.add("ppControlN", str(c["patients"]), "published patients without cancer (control)", src)
        N.add("ppControlReferred", str(c["referred"]), "of those, referred (tiers 1 and 2)", src)
        N.add("ppControlPct", _f(100 * c["referred"] / c["patients"]), "control referred %", src)


def notes(N: Numbers, res: Path, half: str):
    src = res / f"notes_{half}_cases.csv"
    if not src.exists():
        return
    d = pd.read_csv(src)
    extra = res / f"notes_{half}_cues.csv"
    if "cues" not in d and extra.exists():
        d = d.merge(pd.read_csv(extra), on="case", how="left")     # scripts/cue_subset.py, for runs made before the cues
    for col in ("refer", "share_flag", "family_rules", "markers", "tumour_rules", "patient_rules"):
        if col in d:
            d[col] = _bool(d[col])
    d["paper"] = d.case.map(paper_of)
    syn, oth = d[d.group == "syndrome"], d[d.group != "syndrome"]
    H = cap(half)
    what = lambda x: f"case-report notes, {half}: {x}"
    N.add(f"notes{H}Syndrome", str(len(syn)), what("syndrome notes"), src)
    N.add(f"notes{H}Other", str(len(oth)), what("other tumour notes"), src)
    N.add(f"notes{H}Papers", str(d.paper.nunique()), what("papers"), src)
    for name, m in (("TierOne", d.tier.eq("criteria")), ("TierBoth", d.refer), ("ShareFlag", d.share_flag)):
        v, ci = _ci(m[syn.index], syn.label)
        N.add(f"notes{H}{name}Sens", v, what(f"{name} sensitivity %"), src)
        N.add(f"notes{H}{name}SensCI", ci, what(f"{name} sensitivity, 95% interval over syndromes"), src)
        v, ci = _ci(~m[oth.index], oth.paper)
        N.add(f"notes{H}{name}Spec", v, what(f"{name} specificity %"), src)
        N.add(f"notes{H}{name}SpecCI", ci, what(f"{name} specificity, 95% interval over papers"), src)
    N.add(f"notes{H}AucShare", _f(auc(syn.share, oth.share), 2), what("AUC, probability share on syndromes"), src)
    N.add(f"notes{H}AucYield", _f(auc(syn["yield"].dropna(), oth["yield"].dropna()), 2), what("AUC, expected yield"), src)
    lyn = syn[syn.label.isin(["Lynch", "Muir-Torre", "CMMRD"])]
    N.add(f"notes{H}AucPremm", _f(auc(lyn.premm5.dropna(), oth.premm5.dropna()), 2), what("AUC, PREMM5 (Lynch-family notes)"), src)
    for k, col in (("Without", "family_rank_without_evidence"), ("With", "family_rank")):
        for t in (1, 3, 10):
            N.add(f"notes{H}Fam{k}Top{['', 'One', '', 'Three'][t] if t < 10 else 'Ten'}", _f(100 * (syn[col] <= t).mean()),
                  what(f"family Top-{t} %, {k.lower()} the tumour-age and pedigree evidence"), src)
        tgt = syn[syn.label.isin(TARGETS)]
        N.add(f"notes{H}Target{k}TopOne", _f(100 * (tgt[col] <= 1).mean()),
              what(f"Li-Fraumeni, Lynch and HBOC notes ({len(tgt)}): family Top-1 %, {k.lower()} the evidence"), src)
    N.add(f"notes{H}TargetN", str(int(syn.label.isin(TARGETS).sum())), what("Li-Fraumeni, Lynch and HBOC notes"), src)
    for lab in TARGETS:
        N.add(f"notes{H}N{re.sub(r'[^A-Za-z]', '', lab)}", str(int(syn.label.eq(lab).sum())), what(f"{lab} notes"), src)
    clin = syn.label.isin(CLINICAL)
    N.add(f"notes{H}ClinicalPct", _f(100 * clin.mean()), what("NF1, tuberous sclerosis and Gorlin notes, % of syndrome notes"), src)
    for k, s_ in (("Clinical", syn[clin]), ("NonClinical", syn[~clin])):
        name = "NF1, tuberous sclerosis and Gorlin notes" if k == "Clinical" else "syndrome notes without NF1, TSC, Gorlin"
        N.add(f"notes{H}{k}N", str(len(s_)), what(name), src)
        N.add(f"notes{H}{k}Syndromes", str(s_.label.nunique()), what(f"{name}: syndromes"), src)
        for m, col in (("TierOne", s_.tier.eq("criteria")), ("TierBoth", s_.refer)):
            v, ci = _ci(col, s_.label) if len(s_) else ("–", "–")
            N.add(f"notes{H}{k}{m}Sens", v, what(f"{name}: {m} sensitivity %"), src)
            N.add(f"notes{H}{k}{m}SensCI", ci, what(f"{name}: {m} sensitivity, 95% interval over syndromes"), src)
        N.add(f"notes{H}{k}FamTopThree", _f(100 * (s_.family_rank <= 3).mean()) if len(s_) else "–",
              what(f"{name}: family Top-3 %"), src)
    if "cues" in d:
        cue = d.cues.fillna("").astype(str).str.len() > 0
        N.add(f"notes{H}CuePct", _f(100 * cue[syn.index].mean()), what("syndrome notes with a cue %"), src)
        for k, m in (("NoCue", ~cue), ("Cue", cue)):
            s = syn[m[syn.index]]
            v, ci = _ci(s.tier.eq("criteria"), s.label) if len(s) else ("–", "–")
            N.add(f"notes{H}{k}N", str(len(s)), what(f"syndrome notes, {k}"), src)
            N.add(f"notes{H}{k}TierOneSens", v, what(f"tier 1 sensitivity %, {k}"), src)
            N.add(f"notes{H}{k}TierOneSensCI", ci, what(f"tier 1 sensitivity, 95% interval, {k}"), src)
    if {"tumour_rules", "markers", "family_rules"} <= set(d):
        pub = d.tumour_rules | d.markers | d.family_rules
        v, _ = _ci(pub[syn.index], syn.label)
        N.add(f"notes{H}PublishedSens", v, what("published guideline rules alone: sensitivity %"), src)
        v, _ = _ci(~pub[oth.index], oth.paper)
        N.add(f"notes{H}PublishedSpec", v, what("published guideline rules alone: specificity %"), src)


def tp53(N: Numbers, res: Path):
    src = res / "tp53_test_cases.csv"
    if not src.exists():
        return
    d = pd.read_csv(src)
    for col in ("proband", "chompret", "refer", "whole"):
        d[col] = _bool(d[col])
    for name, keep in SUBSETS:
        s, k = d[keep(d)], re.sub(r"[^A-Za-z]", "", name.title())
        N.add(f"tp{k}N", str(len(s)), f"TP53 test families, {name}: carriers", src)
        for col, w in (("without the evidence", "Without"), ("both (current weights)", "With")):
            for t, tn in ((1, "One"), (3, "Three"), (10, "Ten")):
                N.add(f"tp{k}{w}Top{tn}", _f(100 * (s[col] <= t).mean()), f"TP53, {name}: Li-Fraumeni family Top-{t} %, {w.lower()} the evidence", src)
        N.add(f"tp{k}Referred", _f(100 * s.refer.mean()), f"TP53, {name}: referred %", src)
        N.add(f"tp{k}Chompret", _f(100 * s.chompret.mean()), f"TP53, {name}: Chompret met %", src)


DEFAULT_LLM = "Qwen-Qwen2.5-7B-Instruct"
DIGITS = "Zero One Two Three Four Five Six Seven Eight Nine".split()


def model_tag(slug: str) -> str:
    # a macro-safe name for a model other than the default: Qwen-Qwen2.5-32B-Instruct-AWQ -> QwenThreeTwoB
    slug = re.sub(r"-(criteria|keep)$", "", re.sub(r"-(criteria|keep)$", "", slug))
    if slug == DEFAULT_LLM:
        return ""
    name = slug.split("-", 1)[-1]                                  # drop the organisation
    name = re.sub(r"(?i)-?(instruct|awq|gptq|chat|it)\b", "", name)
    name = re.sub(r"\d+(?:\.\d+)?", lambda m: "" if "." in m.group() else "".join(DIGITS[int(c)] for c in m.group()), name)
    return "".join(w[:1].upper() + w[1:] for w in re.split(r"[^A-Za-z]+", name) if w)


def llm(N: Numbers, res: Path):
    for f in sorted((res / "llm_referral").glob("notes_*_*.csv")):
        half = f.stem.split("_")[1]
        # variants of the baseline (scripts/llm_referral_onco.py --criteria, --masked keep) get their own names, and so
        # does any model other than the default 7B one (e.g. llmFreshQwenThreeTwoBCriteriaKeepSens)
        variant = "".join(k.title() for k in ("criteria", "keep") if f.stem.endswith(k) or f"-{k}-" in f.stem)
        variant = model_tag(f.stem.split("_", 2)[2]) + variant
        sysf = res / f"notes_{half}_cases.csv"
        d = pd.read_csv(f)
        d = d[_bool(d.parsed)]
        if sysf.exists():
            d = d.merge(pd.read_csv(sysf)[["case"]], on="case")
        d["paper"], d["llm"] = d.case.map(paper_of), _bool(d.llm_refer)
        H = cap(half) + variant
        for k, s in (("", d), ("NoCue", d[(d.group != "syndrome") | ~_bool(d.cue)])):
            syn, oth = s[s.group == "syndrome"], s[s.group != "syndrome"]
            v, ci = _ci(syn.llm, syn.label)
            N.add(f"llm{H}{k}Sens", v, f"language model alone, {half} notes{' without a cue' if k else ''}: sensitivity %", f)
            N.add(f"llm{H}{k}SensCI", ci, "95% interval over syndromes", f)
            v, ci = _ci(~oth.llm, oth.paper)
            N.add(f"llm{H}{k}Spec", v, f"language model alone, {half} notes: specificity %", f)
            N.add(f"llm{H}{k}SpecCI", ci, "95% interval over papers", f)
        N.add(f"llm{H}Notes", str(len(d)), f"language model, {half}: notes with a parsed reply", f)
        if not sysf.exists():
            continue
        # paired with the system on the same notes: McNemar's exact test and a paired bootstrap interval
        sy = pd.read_csv(sysf)[["case", "tier", "family_rank"]]
        p = d.merge(sy, on="case")
        syn, oth = p[p.group == "syndrome"], p[p.group != "syndrome"]
        for name, sys_ in (("TierOne", lambda x: x.tier.eq("criteria")), ("TierBoth", lambda x: x.tier.isin(["criteria", "pattern"]))):
            a, b = sys_(syn).values, syn.llm.values
            x, y, pv = _mcnemar(a, b)
            lo, hi = _boot_diff(a, b, syn.label)
            N.add(f"llm{H}Pair{name}SensDiff", f"{100 * (a.mean() - b.mean()):+.1f}", f"{half}: {name} minus language model, sensitivity points", f)
            N.add(f"llm{H}Pair{name}SensDiffCI", f"{lo:+.1f} to {hi:+.1f}", "paired 95% interval over syndromes", f)
            N.add(f"llm{H}Pair{name}SensP", _p(pv), "exact McNemar p, syndrome notes", f)
            N.add(f"llm{H}Pair{name}SensOnlySystem", str(x), "syndrome notes referred by the system only", f)
            N.add(f"llm{H}Pair{name}SensOnlyModel", str(y), "syndrome notes referred by the language model only", f)
            a, b = ~sys_(oth).values, ~oth.llm.values
            x, y, pv = _mcnemar(a, b)
            lo, hi = _boot_diff(a, b, oth.paper)
            N.add(f"llm{H}Pair{name}SpecDiff", f"{100 * (a.mean() - b.mean()):+.1f}", f"{half}: {name} minus language model, specificity points", f)
            N.add(f"llm{H}Pair{name}SpecDiffCI", f"{lo:+.1f} to {hi:+.1f}", "paired 95% interval over papers", f)
            N.add(f"llm{H}Pair{name}SpecP", _p(pv), "exact McNemar p, other tumour notes", f)
        # discrimination of the model's stated probability, and its sensitivity at tier 1's specificity
        if "llm_probability" in p:
            from .review import sens_at
            from .notes import auc
            q = p.llm_probability.fillna(0).values + 1e-3 * p.llm.values
            ys = (p.group == "syndrome").values
            N.add(f"llm{H}Auc", _f(auc(q[ys], q[~ys]), 2), f"{half}: AUC of the language model's probability", f)
            spec1 = 1 - oth.tier.eq("criteria").mean()
            N.add(f"llm{H}SensAtTierOneSpec", _f(100 * sens_at(q[ys], q[~ys], spec1)),
                  f"{half}: model sensitivity % at tier 1's specificity", f)
        clin = syn.label.isin(CLINICAL)
        for k, s_ in (("Clinical", syn[clin]), ("NonClinical", syn[~clin])):
            v, ci = _ci(s_.llm, s_.label) if len(s_) else ("–", "–")
            N.add(f"llm{H}{k}Sens", v, f"language model, {half}: sensitivity %, {k.lower()} syndrome notes", f)


def yields(N: Numbers, res: Path):
    src = res / "yield_calibration.json"
    if not src.exists():
        return
    js = json.loads(src.read_text(encoding="utf-8"))
    sm = js["summary"]
    N.add("yieldGroups", str(sm["groups"]), "published cancer-type groups the expected yield is checked against", src)
    N.add("yieldSpearman", _f(sm["spearman_relative"], 2), "Spearman correlation, model against published relative yield", src)
    N.add("yieldFoldError", _f(sm["median_fold_error"], 2), "median fold error of the relative yield", src)
    N.add("yieldGroupsTable", js["groups"], "the groups", src)


def images(N: Numbers, res: Path, half: str):
    """Image context on MultiCaRe case reports (scripts/eval_images_multicare.py): the syndrome's rank with and without
    image findings, the kind check and the findings against the captions, per half."""
    folder = lambda x: res / ("images_multicare" if x == "dev" else f"images_multicare_{x}")
    parts = ("dev", "test") if half == "all" else (half,)   # all: both halves pooled (dev also chose the settings)
    if not all((folder(x) / "cases.csv").exists() for x in parts):
        return
    c = pd.concat([pd.read_csv(folder(x) / "cases.csv") for x in parts], ignore_index=True)
    g = pd.concat([pd.read_csv(folder(x) / "groups.csv") for x in parts], ignore_index=True)
    h, src = "img" + cap(half), " + ".join(str(folder(x) / "report.md") for x in parts)
    N.add(h + "Cases", str(len(c)), f"images, {half}: cases", src)
    N.add(h + "Groups", str(len(g)), f"images, {half}: image groups", src)
    for col, name in (("rank_text", "Text"), ("rank_text_images", "WithImages")):
        r = pd.to_numeric(c[col], errors="coerce")
        for k, word in ((1, "One"), (3, "Three"), (10, "Ten")):
            N.add(f"{h}{name}Top{word}", _f(100 * (r <= k).mean()), f"images, {half}: true syndrome in the top {k} %, "
                  + ("case text alone" if name == "Text" else "case text + image findings"), src)
    ra, rb = pd.to_numeric(c["rank_text"], errors="coerce"), pd.to_numeric(c["rank_text_images"], errors="coerce")
    N.add(h + "MovedUp", str(int((rb < ra).sum())), f"images, {half}: cases where images moved the syndrome up", src)
    N.add(h + "MovedDown", str(int((rb > ra).sum())), f"images, {half}: cases where images moved the syndrome down", src)
    N.add(h + "KindAccepted", _f(100 * _bool(g["accepted"]).mean()), f"images, {half}: groups accepted by the "
          "kind check %", src)
    for sec, part in [("all", g)] + [(x, g[g["section"] == x]) for x in ("scan", "pathology", "skin")]:
        for mode in ("single", "consensus"):
            found, right = part[f"{mode}_found"].sum(), part[f"{mode}_right"].sum()
            key = f"{h}{sec.capitalize()}{mode.capitalize()}Precision"
            N.add(key, _f(100 * right / found) if found else "–", f"images, {half}, {sec}: {mode} precision against "
                  "the captions %", src)
            N.add(key + "N", str(int(found)), f"images, {half}, {sec}: {mode} findings", src)


def review(N: Numbers, res: Path):
    # python -m onco review: operating points against the language model, false referrals, the relative screen
    src = res / "review.json"
    if not src.exists():
        return
    js = json.loads(src.read_text(encoding="utf-8"))
    op = js.get("operating points") or {}
    if op:
        N.add("revAucSystem", _f(op["auc system"], 2), "fresh: AUC of the system (criterion first, then share)", src)
        N.add("revAucModel", _f(op["auc model"], 2), "fresh: AUC of the language model's probability", src)
        lo, hi = op["auc diff CI"]
        N.add("revAucDiff", f"{op['auc system'] - op['auc model']:+.2f}", "fresh: AUC difference, system minus model", src)
        N.add("revAucDiffCI", f"{lo:+.2f} to {hi:+.2f}", "paired 95% interval", src)
        N.add("revModelSensAtTierOneSpec", _f(100 * op["model sens at tier1 spec"]), "model sensitivity % at tier 1's specificity", src)
        lo, hi = op["tier1 minus model at tier1 spec CI"]
        N.add("revTierOneMinusModelCI", f"{100 * lo:+.1f} to {100 * hi:+.1f}", "tier 1 minus model at matched specificity, 95% interval", src)
        N.add("revModelSensAtTierBothSpec", _f(100 * op["model sens at tiers12 spec"]), "model sensitivity % at tiers 1+2 specificity", src)
        N.add("revSystemSensAtModelSpec", _f(100 * op["system sens at model spec"]), "system sensitivity % at the model's specificity", src)
        lo, hi = op["system minus model at model spec CI"]
        N.add("revSystemMinusModelCI", f"{100 * lo:+.1f} to {100 * hi:+.1f}", "system minus model at the model's specificity, 95% interval", src)
    fp = js.get("false positives") or {}
    if fp:
        N.add("revFalseTierOne", str(fp["tier1"]), "fresh: other tumour reports meeting a criterion", src)
        for k, name in (("tumour_rules", "Tumour"), ("patient_rules", "Patient"), ("family_rules", "Family"), ("markers", "Markers")):
            N.add(f"revFalse{name}", str(fp["by group"][k]), f"of those, by {k}", src)
    rs = js.get("rescored") or {}
    if rs:
        for k, name in (("current code", "Current"), ("masked sentences dropped", "Dropped")):
            v = rs[k]
            N.add(f"rev{name}TierOneSens", _f(100 * v["tier1"][0]), f"fresh rescored, {k}: tier 1 sensitivity %", src)
            N.add(f"rev{name}TierOneSpec", _f(100 * v["tier1"][1]), f"fresh rescored, {k}: tier 1 specificity %", src)
        w, wo = rs["any target first, with / without"]
        N.add("revTargetFirstWith", str(w), "other tumour reports with Li-Fraumeni, Lynch or HBOC first, with the terms", src)
        N.add("revTargetFirstWithout", str(wo), "the same, without the terms", src)
    sc = js.get("screen") or {}
    if sc:
        N.add("revMissedNoRelative", str(sc["missed without relative"]), "unflagged syndrome reports without a scorable relative", src)
        N.add("revScreenRelative", str(sc["screen finds a relative with a tumour"]), "of those, a relative with a tumour named in the note (screen)", src)
        N.add("revScreenDenied", str(sc["family history denied"]), "of those, a family history denied", src)



COLLECT = [phenopacket, lambda N, r: [notes(N, r, h) for h in ("dev", "fresh", "fresh2", "fresh3")], tp53, llm, yields,
           lambda N, r: [images(N, r, h) for h in ("dev", "test", "all")], review]


def collect(res="results") -> Numbers:
    N = Numbers()
    for f in COLLECT:
        f(N, Path(res))
    return N


def tables(N: Numbers) -> dict[str, str]:
    g = N.get
    H = cap
    halves = [h for h in ("dev", "fresh", "fresh2", "fresh3") if f"notes{H(h)}Syndrome" in N.rows]
    pair = lambda a, b: f"{a} / {b}"
    rows = [
        ["syndrome / other tumour notes"] + [pair(g(f"notes{H(h)}Syndrome"), g(f"notes{H(h)}Other")) for h in halves],
        ["tier 1 (refer): sensitivity / specificity %"] + [pair(g(f"notes{H(h)}TierOneSens"), g(f"notes{H(h)}TierOneSpec")) for h in halves],
        ["tiers 1 and 2: sensitivity / specificity %"] + [pair(g(f"notes{H(h)}TierBothSens"), g(f"notes{H(h)}TierBothSpec")) for h in halves],
        ["tier 1 sensitivity, notes without / with a cue %"] + [pair(g(f"notes{H(h)}NoCueTierOneSens"), g(f"notes{H(h)}CueTierOneSens")) for h in halves],
        ["earlier share flag (superseded): sensitivity / specificity %"] + [pair(g(f"notes{H(h)}ShareFlagSens"), g(f"notes{H(h)}ShareFlagSpec")) for h in halves],
        ["AUC: probability share / expected yield / PREMM5"] + [" / ".join(g(f"notes{H(h)}Auc{k}") for k in ("Share", "Yield", "Premm")) for h in halves],
        ["family Top-1 / Top-3 %, without → with the tumour-age and pedigree evidence"] + [
            f"{g(f'notes{H(h)}FamWithoutTopOne')} → {g(f'notes{H(h)}FamWithTopOne')} / {g(f'notes{H(h)}FamWithoutTopThree')} → {g(f'notes{H(h)}FamWithTopThree')}" for h in halves],
        ["Li-Fraumeni, Lynch and HBOC notes: family Top-1 %"] + [
            f"{g(f'notes{H(h)}TargetWithoutTopOne')} → {g(f'notes{H(h)}TargetWithTopOne')} (n = {g(f'notes{H(h)}TargetN')})" for h in halves]]
    if any(f"llm{H(h)}Sens" in N.rows for h in halves):
        rows.append(["language model alone: sensitivity / specificity %"] + [pair(g(f"llm{H(h)}Sens"), g(f"llm{H(h)}Spec")) for h in halves])
    out = {"onetime": table([""] + halves, rows)}
    pp = lambda grp, m: f"{g(f'ppHeld{grp}{m}TopOne')} / {g(f'ppHeld{grp}{m}TopTen')}"
    out["heldout"] = table(["method", "CPS, tumour reported", "CPS, no tumour yet", "other tumour patients"], [
        ["ranker", pp("CpsTumour", "Ranker"), pp("Cps", "Ranker"), pp("Other", "Ranker")],
        ["combined", pp("CpsTumour", "Combined"), pp("Cps", "Combined"), pp("Other", "Combined")],
        ["combined, rank among CPS only", pp("CpsTumour", "AmongSyndromes"), pp("Cps", "AmongSyndromes"), "–"],
        ["combined, rank among syndrome families", pp("CpsTumour", "AmongFamilies"), pp("Cps", "AmongFamilies"), "–"],
        ["ranker + gene", pp("CpsTumour", "RankerGene"), pp("Cps", "RankerGene"), pp("Other", "RankerGene")],
        ["combined + gene", pp("CpsTumour", "CombinedGene"), pp("Cps", "CombinedGene"), pp("Other", "CombinedGene")]])
    ci = lambda k: f"{g(k)}% ({g(k + 'CI')})"
    out["heldout-referral"] = table(["held-out measure", "value"], [
        ["referral, tier 1 (a criterion): sensitivity, CPS patients", ci("ppHeldTierOneSens")],
        ["referral, tier 1: specificity, other tumour patients", ci("ppHeldTierOneSpec")],
        ["referral, tiers 1 and 2: sensitivity, CPS patients", ci("ppHeldTierBothSens")],
        ["referral, tiers 1 and 2: specificity, other tumour patients", ci("ppHeldTierBothSpec")],
        ["published patients without cancer referred (control)", f"{g('ppControlPct')}% ({g('ppControlReferred')} of {g('ppControlN')})"],
        ["causal gene among suggested genes, top 10 only", f"{g('ppHeldPanelTop')}%"],
        ["causal gene among suggested genes, with syndrome families", f"{g('ppHeldPanelFamilies')}% (dev {g('ppDevPanelFamilies')}%)"]])
    if "ppHeldCpsTumourOnceRanker" in N.rows:
        out["ranking-drop"] = table(["held-out CPS, tumour reported: Top-1 %", "ranker", "combined"], [
            ["all patients", g("ppHeldCpsTumourRankerTopOne"), g("ppHeldCpsTumourCombinedTopOne")],
            ["each disease counted once", g("ppHeldCpsTumourOnceRanker"), g("ppHeldCpsTumourOnceCombined")],
            [g("ppHeldCpsTumourLargestName"), g("ppHeldCpsTumourWithoutLargestRanker"), g("ppHeldCpsTumourWithoutLargestCombined")],
            ["dev, all patients", g("ppDevCpsTumourRankerTopOne"), g("ppDevCpsTumourCombinedTopOne")]])
    if "yieldGroupsTable" in N.rows:
        out["yield-calibration"] = table(["cancer type", "cohort", "published %", "published relative", "model relative"], [
            [x["type"], x["cohort"], f"{x['published']:.1f}", f"{x['published_relative']:.2f}", f"{x['model_relative']:.2f}"]
            for x in N["yieldGroupsTable"]]) + (f"\n\nSpearman correlation of the relative yields {g('yieldSpearman')} over "
                                                 f"{g('yieldGroups')} groups; median fold error {g('yieldFoldError')}.")
    tp = [(n, re.sub(r"[^A-Za-z]", "", n.title())) for n, _ in SUBSETS]
    out["tp53"] = table(["carriers", "n", "Top-1 %", "Top-3 %", "Top-10 %", "referred %", "Chompret met %"], [
        [n, g(f"tp{k}N")] + [f"{g(f'tp{k}WithoutTop{t}')} → {g(f'tp{k}WithTop{t}')}" for t in ("One", "Three", "Ten")]
        + [g(f"tp{k}Referred"), g(f"tp{k}Chompret")] for n, k in tp if f"tp{k}N" in N.rows])
    return out


REGION = re.compile(r"(<!-- numbers:([\w-]+) -->\n)(?:(?:(?!<!-- numbers:).)*?\n)?(<!-- /numbers -->)", re.S)


def fill(path, T: dict[str, str]) -> int:
    # replace each <!-- numbers:NAME --> ... <!-- /numbers --> region with the generated table NAME
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    p.write_text(REGION.sub(lambda m: m.group(1) + T[m.group(2)] + "\n" + m.group(3) if m.group(2) in T else m.group(0), text), encoding="utf-8")
    return sum(m.group(2) in T for m in REGION.finditer(text))


def write(res="results", readme=None) -> Numbers:
    N, res = collect(res), Path(res)
    T = tables(N)
    md = ["# Numbers", "Every number quoted in the README and the paper, with the results file it comes from "
          "(`python -m onco numbers`). Nothing is scored again.",
          table(["key", "value", "what", "source"], [[k, v["value"], v["what"], v["source"]] for k, v in N.rows.items()
                                                     if isinstance(v["value"], str)])]
    md += [f"## {k}\n\n{v}" for k, v in T.items()]
    (res / "numbers.md").write_text("\n\n".join(md) + "\n", encoding="utf-8")
    (res / "numbers.json").write_text(json.dumps(N.rows, indent=1), encoding="utf-8")
    tex = lambda v: str(v).replace("%", r"\%").replace("–", "--")
    (res / "numbers.tex").write_text("% generated by python -m onco numbers from the results files; do not edit\n" + "".join(
        f"\\newcommand{{\\hb{k[0].upper() + k[1:]}}}{{{tex(v['value'])}}}\n" for k, v in N.rows.items()
        if isinstance(v["value"], str)), encoding="utf-8")
    if readme:
        print(f"filled {fill(readme, T)} regions in {readme}")
    print(f"{len(N.rows)} numbers -> {res / 'numbers.md'}, numbers.json, numbers.tex")
    return N
