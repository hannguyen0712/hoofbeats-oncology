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
CONTROLS = 500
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
    dev = set(json.loads(Path(split_file).read_text(encoding="utf-8"))["dev_diseases"])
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


def controls(e: Engine, n=CONTROLS) -> list:
    # published patients with a rare disease that is not a CPS and no tumour: how often the oncology layer refers them
    cs = sorted((c for c in e.cases if c.truth[0] not in e.cps.diseases and not e.cps.tumours(c)), key=lambda c: c.case_id)
    random.Random("oncology:controls").shuffle(cs)
    return cs[:n]


def run(e: Engine, out="results", split_file="configs/split.json"):
    rows = []
    for i, (split, kind, c) in enumerate(pool(e, split_file)):
        R = e.ranks(c, c.leak)
        order = R.pop("order")
        f = e.referral(c, c.leak)
        rows.append({"split": split, "group": kind, "case": c.case_id, "truth": c.truth[0], "tier": f["tier"], "refer": f["refer"],
                     "combined first": order[0], "findings": "|".join(sorted(e.r.terms(c))),
                     "evaluable": any(e.r.db.annotations(c.truth[0], c.leak)), **R,
                     **{f"panel {n}": bool(set(e.cps.panel(order, families=f)) & set(c.genes))
                        for n, f in (("top", False), ("families", True))},
                     **{f"panel {n} size": len(e.cps.panel(order, families=f)) for n, f in (("top", False), ("families", True))}})
        if i % 50 == 0:
            print(f"[evaluate] {i} patients", flush=True)
    for c in controls(e):
        f = e.referral(c, c.leak)
        rows.append({"split": "control", "group": "other, no tumour", "case": c.case_id, "truth": c.truth[0],
                     "tier": f["tier"], "refer": f["refer"], "share": f["share"]})
    df = pd.DataFrame(rows)
    Path(out).mkdir(parents=True, exist_ok=True)
    df.to_csv(Path(out, "cases.csv"), index=False)
    report(df, e, out)
    return df


def flag_threshold(dev):
    pos = np.sort(dev[dev.group.str.startswith("cps")].share.values)
    return float(pos[int(math.floor(0.1 * len(pos)))])


def by_disease(x, e: Engine) -> tuple[list[list], dict]:
    # where the ranker and the combined ranking disagree at Top-1, one row per disease, and the group's Top-1 with each
    # disease counted once and without its largest disease
    top1 = lambda v: float(np.mean([1.0 if r == r and r is not None and r <= 1 else 0.0 for r in v]))
    rows = []
    for d, g in x.groupby("truth"):
        r, c = top1(g.ranker), top1(g.combined)
        if r != c:
            first = g["combined first"].mode().iloc[0]
            rows.append([e.r.db.names.get(d, d), len(g), g.findings.nunique(), f"{100 * r:.0f}", f"{100 * c:.0f}",
                         f"{e.r.db.names.get(first, first)}" + (" (CPS)" if first in e.cps.diseases else " (not a CPS)")])
    big = x.truth.value_counts().index[0]
    rest = x[x.truth != big]
    per = x.groupby("truth")
    summary = {"each disease once": [100 * per.ranker.apply(top1).mean(), 100 * per.combined.apply(top1).mean()],
               f"without {e.r.db.names.get(big, big)} ({(x.truth == big).sum()} patients)": [100 * top1(rest.ranker),
                                                                                         100 * top1(rest.combined)]}
    return sorted(rows, key=lambda r: -r[1]), summary


def report(df, e: Engine, out):
    t = flag_threshold(df[df.split == "dev"])
    fams = len(e.cps.grouped(sorted(e.cps.diseases)))
    hit = lambda x, k: np.array([1.0 if v == v and v is not None and v <= k else 0.0 for v in x])
    rr = lambda x: np.array([1.0 / v if v == v and v else 0.0 for v in x])
    parts = [f"# Oncology evaluation ({time.strftime('%Y-%m-%d')})",
             f"{len(e.cps.diseases)} cancer predisposition syndromes (CPS). Up to {CAP} published patients per disease "
             "and group; dev = diseases on the dev side of configs/split.json, held = the rest. Each patient's own papers "
             "are removed from the knowledge base before scoring. Referral: tier 1, a published criterion (family history, "
             "tumour result, tumour testing guideline, whole-patient); tier 2, no criterion but 85% or more of the "
             "probability on syndromes. Patients come with findings only (no notes, relatives or tumour results). "
             f"The earlier share flag (threshold for 90% dev sensitivity: {t:.3f}; shipped: {FLAG}) is superseded by the "
             "tiers and kept only for comparison. Intervals: 95% bootstrap over diseases. "
             f"Ranks among syndromes count only the {len(e.cps.diseases)} CPS, and ranks among syndrome families only "
             f"their {fams} families, not all {len(e.r.diseases)} diseases: a random order of the families would put the "
             f"right one in the top 10 for {100 * 10 / fams:.1f}% of patients."]
    js = {"threshold": t, "ranking": {"syndromes": len(e.cps.diseases), "families": fams, "random family Top-10": 100 * 10 / fams}}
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
                if "ranker among syndrome families" in x:
                    a = x["ranker among syndrome families"]
                    rows.append(["ranker, rank among syndrome families", pct(boot_ci(hit(a, 1), g)),
                                 pct(boot_ci(hit(a, 10), g)), pct(boot_ci(rr(a), g))])
            js[f"{split} {grp}"] = rows
            parts.append(f"## {split}, {grp} ({len(x)} patients, {x.truth.nunique()} diseases)\n\n"
                         + table(["method", "Top-1", "Top-10", "MRR"], rows))
            if grp.startswith("cps") and "combined first" in x:
                diff, summary = by_disease(x, e)
                js[f"{split} {grp} by disease"] = {"diseases": diff, "summary": summary}
                parts.append("Ranker against combined at Top-1, diseases where they differ:\n\n"
                             + table(["disease", "patients", "distinct finding sets", "ranker Top-1 %", "combined Top-1 %",
                                      "combined ranks first (most often)"], diff) + "\n\n"
                             + table(["Top-1 %", "ranker", "combined"], [[k, f"{a:.1f}", f"{b:.1f}"] for k, (a, b) in summary.items()]))
        cp, ot = s[s.group.str.startswith("cps")], s[s.group == "other + tumour"]
        auc = float(((cp.share.values[:, None] > ot.share.values[None]).mean()
                     + 0.5 * (cp.share.values[:, None] == ot.share.values[None]).mean()))
        rows = []
        for name, m in (("referral, tier 1 (a criterion)", lambda x: x.tier == "criteria"),
                        ("referral, tiers 1 and 2", lambda x: x.refer.astype(bool))):
            rows += [[f"{name}: sensitivity, CPS patients", pct(boot_ci(m(cp), cp.truth))],
                     [f"{name}: specificity, other tumour patients", pct(boot_ci(~m(ot), ot.truth))]]
        rows += [["earlier share flag (superseded): sensitivity, CPS patients", pct(boot_ci(cp.share >= t, cp.truth))],
                 ["earlier share flag (superseded): specificity, other tumour patients", pct(boot_ci(ot.share < t, ot.truth))],
                 ["earlier share flag (superseded): AUC", f"{auc:.2f}"]]
        for n in ("top", "families"):
            rows.append([f"causal gene in panel ({n})", pct(boot_ci(cp[f"panel {n}"], cp.truth))])
            rows.append([f"median panel size ({n})", f"{cp[f'panel {n} size'].median():.0f} genes"])
        js[f"{split} referral"] = dict(rows)
        parts.append(f"## {split}: referral and germline genes\n\n" + table(["measure", "value"], rows))
    c = df[df.split == "control"]
    if len(c):
        rows = [["referral, tier 1 (a criterion)", pct(boot_ci(c.tier == "criteria", c.truth))],
                ["referral, tiers 1 and 2", pct(boot_ci(c.refer.astype(bool), c.truth))]]
        js["control"] = {"patients": len(c), "diseases": int(c.truth.nunique()),
                         "referred": int(c.refer.astype(bool).sum()), **dict(rows)}
        parts.append(f"## Control: published patients without cancer ({len(c)} patients, {c.truth.nunique()} diseases)\n\n"
                     "A seeded sample of patients whose disease is not a CPS and who have no tumour; the share referred "
                     "is the false referral rate outside oncology. They have no ages, notes or relatives, so the "
                     "childhood, family and note-based rules cannot fire.\n\n" + table(["measure", "referred"], rows))
    Path(out, "evaluation.md").write_text("\n\n".join(parts) + "\n")
    Path(out, "evaluation.json").write_text(json.dumps(js, indent=1))
    print("\n\n".join(parts))
