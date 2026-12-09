from __future__ import annotations

import json
import math
import random
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

from .cps import FLAG
from .engine import Engine

CAP = 10
METHODS = ["ranker", "combined", "ranker + gene", "combined + gene"]


def boot_ci(v, groups, n=2000, seed=0):
    v = np.asarray(v, float)
    if not len(v):
        return (math.nan,) * 3
    _, g = np.unique(np.asarray(groups, str), return_inverse=True)
    tot, cnt = np.bincount(g, v), np.bincount(g)
    pick = np.random.default_rng(seed).integers(0, len(cnt), (n, len(cnt)))
    m = tot[pick].sum(axis=1) / cnt[pick].sum(axis=1)
    return float(v.mean()), float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))


def pct(m):
    return "–" if math.isnan(m[0]) else f"{100 * m[0]:.1f} ({100 * m[1]:.1f} to {100 * m[2]:.1f})"


def table(header, rows):
    return "\n".join(["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
                     + ["| " + " | ".join(map(str, r)) + " |" for r in rows])


def pool(e: Engine, split_file="configs/split.json"):
    dev = set(json.loads(Path(split_file).read_text())["dev_diseases"])
    groups = defaultdict(list)
    for c in e.cases:
        d, tum = c.truth[0], bool(e.cps.tumours(c))
        if d in e.cps.diseases or tum:
            kind = ("cps" if d in e.cps.diseases else "other") + (" + tumour" if tum else "")
            groups[("dev" if d in dev else "held", d, kind)].append(c)
    out = []
    for key in sorted(groups):
        cs = sorted(groups[key], key=lambda c: c.case_id)
        random.Random(f"oncology:{key}").shuffle(cs)
        out += [(key[0], key[2], c) for c in cs[:CAP]]
    return out


def run(e: Engine, out="results", split_file="configs/split.json"):
    rows = []
    for i, (split, kind, c) in enumerate(pool(e, split_file)):
        R = e.ranks(c, c.leak)
        order = R.pop("order")
        f = e.referral(c, c.leak)
        rows.append({"split": split, "group": kind, "case": c.case_id, "truth": c.truth[0], "tier": f["tier"], "refer": f["refer"],
                     "evaluable": any(e.r.db.annotations(c.truth[0], c.leak)), **R,
                     **{f"panel {n}": bool(set(e.cps.panel(order, families=f)) & set(c.genes))
                        for n, f in (("top", False), ("families", True))},
                     **{f"panel {n} size": len(e.cps.panel(order, families=f)) for n, f in (("top", False), ("families", True))}})
        if i % 50 == 0:
            print(f"[evaluate] {i} patients", flush=True)
    df = pd.DataFrame(rows)
    Path(out).mkdir(parents=True, exist_ok=True)
    df.to_csv(Path(out, "cases.csv"), index=False)
    report(df, e, out)
    return df


def flag_threshold(dev):
    pos = np.sort(dev[dev.group.str.startswith("cps")].share.values)
    return float(pos[int(math.floor(0.1 * len(pos)))])


def report(df, e: Engine, out):
    t = flag_threshold(df[df.split == "dev"])
    hit = lambda x, k: np.array([1.0 if v == v and v is not None and v <= k else 0.0 for v in x])
    rr = lambda x: np.array([1.0 / v if v == v and v else 0.0 for v in x])
    parts = [f"# Oncology evaluation ({time.strftime('%Y-%m-%d')})",
             f"{len(e.cps.diseases)} cancer predisposition syndromes (CPS). Up to {CAP} published patients per disease "
             "and group; dev = diseases on the dev side of configs/split.json, held = the rest. Each patient's own papers "
             f"are removed from the knowledge base before scoring. Referral: tier 1, a published criterion (family history, "
             "tumour result, tumour testing guideline, whole-patient); tier 2, no criterion but 85% or more of the "
             "probability on syndromes. The earlier share flag is kept for comparison (threshold for 90% dev sensitivity: "
             f"{t:.3f}; shipped: {FLAG}). Patients come with findings only (no notes, relatives or tumour results). "
             "Intervals: 95% bootstrap over diseases."]
    js = {"threshold": t}
    for split in ("dev", "held"):
        s = df[df.split == split]
        for grp in sorted(s.group.unique()):
            x, g = s[s.group == grp], list(s[s.group == grp].truth)
            rows = [[m, pct(boot_ci(hit(x[m], 1), g)), pct(boot_ci(hit(x[m], 10), g)), pct(boot_ci(rr(x[m]), g))] for m in METHODS]
            if grp.startswith("cps"):
                a = x["among syndromes"]
                rows.append(["combined, rank among syndromes only", pct(boot_ci(hit(a, 1), g)),
                             pct(boot_ci(hit(a, 10), g)), pct(boot_ci(rr(a), g))])
                a = x["among syndrome families"]
                rows.append(["combined, rank among syndrome families", pct(boot_ci(hit(a, 1), g)),
                             pct(boot_ci(hit(a, 10), g)), pct(boot_ci(rr(a), g))])
            js[f"{split} {grp}"] = rows
            parts.append(f"## {split}, {grp} ({len(x)} patients, {x.truth.nunique()} diseases)\n\n"
                         + table(["method", "Top-1", "Top-10", "MRR"], rows))
        cp, ot = s[s.group.str.startswith("cps")], s[s.group == "other + tumour"]
        auc = float(((cp.share.values[:, None] > ot.share.values[None]).mean()
                     + 0.5 * (cp.share.values[:, None] == ot.share.values[None]).mean()))
        rows = [["share flag: sensitivity, CPS patients", pct(boot_ci(cp.share >= t, cp.truth))],
                ["share flag: specificity, other tumour patients", pct(boot_ci(ot.share < t, ot.truth))],
                ["share flag: AUC", f"{auc:.2f}"]]
        if "tier" in s:
            for name, m in (("tier 1 (a criterion)", lambda x: x.tier == "criteria"), ("tiers 1 and 2", lambda x: x.refer.astype(bool))):
                rows += [[f"{name}: sensitivity, CPS patients", pct(boot_ci(m(cp), cp.truth))],
                         [f"{name}: specificity, other tumour patients", pct(boot_ci(~m(ot), ot.truth))]]
        for n in ("top", "families"):
            rows.append([f"causal gene in panel ({n})", pct(boot_ci(cp[f"panel {n}"], cp.truth))])
            rows.append([f"median panel size ({n})", f"{cp[f'panel {n} size'].median():.0f} genes"])
        js[f"{split} flag"] = rows
        parts.append(f"## {split}: referral and germline genes\n\n" + table(["measure", "value"], rows))
    Path(out, "evaluation.md").write_text("\n\n".join(parts) + "\n")
    Path(out, "evaluation.json").write_text(json.dumps(js, indent=1))
    print("\n\n".join(parts))
