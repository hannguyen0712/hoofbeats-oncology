"""How often the checks hide a correct sentence: template sentences, written straight from each evidence pack, for the
top 8 diseases of every published patient in the evaluation pool (own paper removed). Every removal is a false one.

    python scripts/template_removals_onco.py      # -> results/template_removals_onco.md
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from collections import Counter
from dataclasses import replace
from onco.engine import Engine
from onco.evaluate import pool
from onco import part4
e = Engine(log=lambda *a: None); r = e.r
n_pat = n_sent = n_rm = 0; why = Counter()
for split, kind, c in pool(e):
    bare = replace(c, genes=[])
    for d in e.ids(e.combined(c, c.leak, genes=False))[:8]:
        x = part4.explain(r, bare, d, c.leak)
        n_sent += sum(len(v) for v in x["kept"].values()) + len(x["removed"]); n_rm += len(x["removed"])
        for y in x["removed"]: why[y["reason"][:60]] += 1
    n_pat += 1
lines = [f"# Template sentences removed by the checks", "",
         f"{n_pat} published patients, top 8 diseases each: {n_sent} template sentences, {n_rm} removed "
         f"({100 * n_rm / n_sent:.2f}%). Every removal hides a correct sentence.", "", "| reason | n |", "|---|---|"]
lines += [f"| {k} | {v} |" for k, v in why.most_common()]
(ROOT / "results/template_removals_onco.md").write_text("\n".join(lines) + "\n")
print("\n".join(lines[:3]))
