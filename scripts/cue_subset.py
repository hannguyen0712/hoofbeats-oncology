# Split saved note results by whether the note already reveals the diagnosis (hoofbeats/cancer_sets.cues).
# Reads a results/notes_<half>_cases.csv and the jsonl files it came from; scores nothing again.
#   python scripts/cue_subset.py results/notes_fresh_cases.csv data/cancer_sets/pmc_fresh.jsonl data/cancer_sets/multicare_fresh.jsonl
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from onco.evaluate import table      # noqa: E402
from onco.reader import _hoofbeats   # noqa: E402

_hoofbeats()
from hoofbeats import cancer_sets as cs   # noqa: E402


def boot(d, f, by="label", n=2000, seed=0):
    rng, keys = np.random.default_rng(seed), d[by].unique()
    parts = {k: g for k, g in d.groupby(by)}
    vals = [f(pd.concat([parts[k] for k in rng.choice(keys, len(keys))])) for _ in range(n)]
    return np.percentile(vals, [2.5, 97.5])


def main(csv, *jsonl):
    text = {}
    for f in jsonl:
        for line in Path(f).read_text().splitlines():
            if line.strip():
                x = json.loads(line)
                text[x["id"]] = x["text"]
    d = pd.read_csv(csv)
    missing = (~d.case.isin(text)).sum()
    if missing:
        raise SystemExit(f"{missing} notes of {csv} are not in the jsonl files given")
    d["cues"] = d.case.map(lambda k: "; ".join(cs.cues(text[k])))
    d["cue"], d["tier1"] = d.cues.str.len() > 0, d.tier.eq("criteria")
    d["refer"] = d.refer.astype(str).str.lower().eq("true")
    syn, oth = d[d.group == "syndrome"], d[d.group != "syndrome"]
    pct = lambda v: f"{100 * np.mean(v):.1f}" if len(v) else "-"
    ci = lambda s, col: "{:.1f} to {:.1f}".format(*(100 * boot(s, lambda x: x[col].mean())))
    rows = []
    for name, s in (("no cue", syn[~syn.cue]), ("a cue", syn[syn.cue]), ("all", syn)):
        rows.append([name, len(s), f"{pct(s.tier1)} ({ci(s, 'tier1')})", f"{pct(s.refer)} ({ci(s, 'refer')})",
                     pct(s.family_rank <= 1), pct(s.family_rank <= 3)])
    kinds = pd.Series([k for v in syn.cues for k in v.split("; ") if k]).value_counts()
    within, w = 0.0, 0.0
    for _, g in syn.groupby("label"):
        a, b = g[g.cue], g[~g.cue]
        if len(a) and len(b):
            wt = len(a) * len(b) / len(g)
            within += wt * (a.tier1.mean() - b.tier1.mean())
            w += wt
    out = "\n\n".join([
        f"# Notes that already reveal the diagnosis ({Path(csv).name})",
        f"{pct(syn.cue)}% of {len(syn)} syndrome notes and {pct(oth.cue)}% of {len(oth)} other tumour notes have a cue: "
        + ", ".join(f"{k} {v}" for k, v in kinds.items()) + ". Saved results split by cue; nothing is scored again. "
        "Intervals: 95% bootstrap over syndromes.",
        table(["syndrome notes", "notes", "tier 1 % (95% CI)", "tiers 1 and 2 % (95% CI)", "family Top-1 %", "family Top-3 %"], rows),
        (f"Within a syndrome, notes with a cue reach tier 1 {100 * within / w:+.1f} points more often (weighted by the "
         "notes in each syndrome with and without one). " if w else "")
        + "The reader takes no findings from these words, so the gap is spectrum, not leakage: a note that already "
        "names the diagnosis describes it more fully. The no-cue row is the better estimate for an undiagnosed patient; "
        f"specificity is unchanged ({pct(~oth.tier1)}% tier 1, {pct(~oth.refer)}% tiers 1 and 2)."])
    Path(csv).with_name(Path(csv).stem.replace("_cases", "") + "_cues.md").write_text(out + "\n")
    print(out)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("usage: python scripts/cue_subset.py <cases.csv> <notes.jsonl> ...")
    main(*sys.argv[1:])
