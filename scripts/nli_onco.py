"""NLI baseline on the oncology adversarial sets: would a general entailment model do the checks' job?

Same model and rule as the hoofbeats comparison (adversarial_part4.py --nli): premise = the cited evidence items'
text, hypothesis = the sentence without its citations; kept if P(entailment) >= 0.5.

    pip install torch transformers          # once (CPU or Apple GPU is fine)
    python scripts/nli_onco.py results/adversarial_onco_fresh.jsonl
    python scripts/nli_onco.py results/adversarial_onco.jsonl --out results/nli_onco_dev.md
"""
import argparse
import json
import sys
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from onco import part4 as g          # noqa: E402
from onco.engine import Engine       # noqa: E402

MODEL = "cross-encoder/nli-deberta-v3-base"


def nli_model(name=MODEL):
    from transformers import pipeline
    clf = pipeline("text-classification", model=name, top_k=None)

    def entails(premise, hypothesis, threshold=0.5):
        scores = {d["label"].lower(): d["score"] for d in clf({"text": premise, "text_pair": hypothesis})}
        return scores.get("entailment", 0.0) >= threshold
    return entails


def main(nli=None):
    p = argparse.ArgumentParser()
    p.add_argument("rows", help="a .jsonl written by scripts/adversarial_onco.py")
    p.add_argument("--out", default="results/nli_onco_fresh.md")
    a = p.parse_args()
    rows = [json.loads(l) for l in open(a.rows)]
    e = Engine()
    r, byid = e.r, {c.case_id: c for c in e.cases}
    nli = nli or nli_model()
    packs, res = {}, defaultdict(lambda: defaultdict(int))
    for i, x in enumerate(rows, 1):
        c = byid[x["case"]]
        key = (x["case"], x["disease"])
        if key not in packs:
            packs[key] = g.build_pack(r, replace(c, genes=[]), x["disease"], c.leak)
        pack = packs[key]
        premise = " ".join(pack[k].text for k in g.cites(x["text"]) if k in pack)
        kept = bool(premise) and nli(premise, g.strip_cites(x["text"]).strip())
        nli_ok = ("kept" if kept else "removed") == x["should"]
        both_kept = kept and x["onco checks"] == "kept"
        cell = res[(x["should"], x["category"])]
        cell["n"] += 1
        cell["onco checks"] += x["onco checks"] == x["should"]
        cell["nli"] += nli_ok
        cell["checks + nli"] += ("kept" if both_kept else "removed") == x["should"]
        if i % 100 == 0:
            print(f"  {i}/{len(rows)}", flush=True)
    cols = ("onco checks", "nli", "checks + nli")
    lines = [f"# NLI baseline ({MODEL}, entailment >= 0.5) on {a.rows}", "",
             "| should be | category | n | " + " | ".join(cols) + " |", "|---|---|---|" + "---|" * len(cols)]
    for (should, cat), v in sorted(res.items()):
        lines.append(f"| {should} | {cat} | {v['n']} | " + " | ".join(f"{100 * v[c] / v['n']:.0f}" for c in cols) + " |")
    for should, label in (("kept", "correct sentences kept"), ("removed", "wrong sentences removed")):
        sub = [v for (s, _), v in res.items() if s == should]
        n = sum(v["n"] for v in sub)
        lines.append(f"| | **{label}** | {n} | " + " | ".join(f"{sum(v[c] for v in sub)}/{n}" for c in cols) + " |")
    md = "\n".join(lines)
    print(md)
    Path(a.out).write_text(md + "\n")
    print("wrote", a.out)


if __name__ == "__main__":
    main()
