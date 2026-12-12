"""The tiered referral against the language model at every operating point, on the same notes: the model's sensitivity
at each threshold on its own probability, the ranking quality (AUC) of both with a paired bootstrap interval, which
rule groups flag the comparison reports, and sensitivity with and without a cue left after masking.

    python scripts/referral_vs_llm_onco.py            # fresh set -> results/referral_vs_llm_fresh.md
    python scripts/referral_vs_llm_onco.py dev        # dev set   -> results/referral_vs_llm_dev.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HALF = (sys.argv[1:] or ["fresh"])[0]
MODEL = "Qwen-Qwen2.5-7B-Instruct"
TIER = {"criteria": 2, "pattern": 1, "low": 0}           # Refer, Consider, Low


def auc(y: np.ndarray, s: np.ndarray) -> float:
    """Mann-Whitney AUC with ties counted as one half."""
    pos, neg = s[y == 1], s[y == 0]
    gt = (pos[:, None] > neg[None, :]).sum() + 0.5 * (pos[:, None] == neg[None, :]).sum()
    return gt / (len(pos) * len(neg))


def pct(x: float) -> str:
    return f"{100 * x:.1f}"


cases = pd.read_csv(ROOT / f"results/notes_{HALF}_cases.csv")
lm = pd.read_csv(ROOT / f"results/llm_referral/notes_{HALF}_{MODEL}.csv")
d = cases.merge(lm[["case", "llm_refer", "llm_probability", "cue"]], on="case")
y = (d["group"] == "syndrome").astype(int).to_numpy()
tier = d["tier"].map(TIER).fillna(0).to_numpy()
graded = tier * 10 + d["share"].fillna(0).to_numpy()     # tiers, ties within a tier broken by the syndrome share
p = d["llm_probability"].fillna(0).to_numpy()
cue = d["cue"].astype(str).str.lower().eq("true").to_numpy()
refer, upper = tier == 2, tier >= 1
sens = lambda f: f[y == 1].mean()
spec = lambda f: 1 - f[y == 0].mean()

rng = np.random.default_rng(0)
diffs, gdiffs = [], []
for _ in range(2000):
    i = rng.integers(0, len(y), len(y))
    if y[i].min() != y[i].max():
        diffs.append(auc(y[i], tier[i]) - auc(y[i], p[i]))
        gdiffs.append(auc(y[i], graded[i]) - auc(y[i], p[i]))
lo, hi = np.percentile(diffs, [2.5, 97.5])
glo, ghi = np.percentile(gdiffs, [2.5, 97.5])

out = [f"# Referral against {MODEL.replace('-', '/', 1)} ({HALF} notes)", "",
       (f"{(y == 1).sum()} syndrome and {(y == 0).sum()} other tumour reports; the model's reply gives a probability "
       f"that testing finds a variant, read here at every threshold."), "",
       "| | sensitivity | specificity |", "|---|---|---|",
       f"| Refer (tier 1) | {pct(sens(refer))} | {pct(spec(refer))} |",
       f"| Refer or Consider | {pct(sens(upper))} | {pct(spec(upper))} |",
       (f"| model's own yes/no | {pct(sens(d['llm_refer'].astype(bool).to_numpy()))} | "
       f"{pct(spec(d['llm_refer'].astype(bool).to_numpy()))} |")]
for t in sorted(set(np.round(p, 2))):
    f = p > t
    if 0 < f.mean() < 1:
        out.append(f"| model probability > {t:.2f} | {pct(sens(f))} | {pct(spec(f))} |")
out += ["", (f"AUC: tiers {auc(y, tier):.3f}, model probability {auc(y, p):.3f}; difference "
        f"{auc(y, tier) - auc(y, p):+.3f} (paired bootstrap 95% interval {lo:+.3f} to {hi:+.3f}, 2,000 resamples of "
        "reports). The model's probability takes few distinct values, so its curve has few points."), "",
        (f"Tiers with ties broken by the syndrome share: AUC {auc(y, graded):.3f}; difference "
         f"{auc(y, graded) - auc(y, p):+.3f} ({glo:+.3f} to {ghi:+.3f})."), "",
        "## What flags the other tumour reports (Refer or Consider)", "",
        f"{int(upper[y == 0].sum())} of {(y == 0).sum()} flagged.", "", "| rule group | reports |", "|---|---|"]
fp = d[(y == 0) & upper]
groups = {"tumour-testing guidelines": "tumour_rules", "tumour test results": "markers",
          "family-history criteria": "family_rules", "whole-patient criteria": "patient_rules"}
for name, col in groups.items():
    out.append(f"| {name} | {int(fp[col].astype(bool).sum())} |")
only = fp["patient_rules"].astype(bool) & ~fp[["tumour_rules", "markers", "family_rules"]].astype(bool).any(axis=1)
out += [f"| whole-patient criteria alone | {int(only.sum())} |",
        f"| syndrome share alone (Consider) | {int((fp['tier'] == 'pattern').sum())} |", "",
        "## A cue left after masking", "",
        "A cue is a syndrome abbreviation, inheritance wording or a test result the masking does not remove.", "",
        "| | notes with a cue | Refer sensitivity, no cue | Refer sensitivity, cue |", "|---|---|---|---|",
        (f"| syndrome reports | {pct(cue[y == 1].mean())}% | {pct(refer[(y == 1) & ~cue].mean())} | "
        f"{pct(refer[(y == 1) & cue].mean())} |"),
        f"| other tumour reports | {pct(cue[y == 0].mean())}% | | |"]
(ROOT / f"results/referral_vs_llm_{HALF}.md").write_text("\n".join(out) + "\n")
print("\n".join(out))
