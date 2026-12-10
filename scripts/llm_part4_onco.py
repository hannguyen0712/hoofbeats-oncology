"""Model-written explanations for oncology cases, checked by Part 4, plus a blind labelling sheet.

Uses the hoofbeats prompt (grounding.make_prompt, prompt v1) and chat client (hoofbeats.llm.MedGemma, with its reply
cache) by import; the evidence pack and checks are this repo's onco/part4.py. Any OpenAI-compatible endpoint works:
vLLM on Sol (scripts/sol_llm_onco.sh) or Ollama on a laptop.

    LLM_ENDPOINT=http://127.0.0.1:11434/v1/chat/completions LLM_MODEL=qwen2.5:7b-instruct \
        python scripts/llm_part4_onco.py --set fresh --top 2
    LLM_OFFLINE=1 python scripts/llm_part4_onco.py ...      # answer from the reply cache only

Writes results/llm_onco/<set>_<model>.jsonl (every sentence, with the check result) and
results/llm_onco/<set>_<model>_labels.csv (sentences in random order, no check results: label each S or U).
"""
import argparse
import csv
import json
import os
import random
import re
import sys
import time
from collections import Counter
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from onco import part4 as g4               # noqa: E402
from onco.engine import Engine             # noqa: E402
from onco.evaluate import pool             # noqa: E402
from onco.reader import _hoofbeats         # noqa: E402

_hoofbeats()                               # puts the hoofbeats repo on sys.path
HB = Path(next(p for p in sys.path if Path(p, "hoofbeats", "data.py").exists()))
sys.path.insert(0, str(HB))
import grounding as hb_grounding           # noqa: E402  (hoofbeats prompt and reply parser)
from hoofbeats.llm import MedGemma         # noqa: E402

MODEL = os.environ.get("LLM_MODEL", "Qwen/Qwen2.5-7B-Instruct")
ENDPOINT = os.environ.get("LLM_ENDPOINT", "http://127.0.0.1:8000/v1/chat/completions")
OFFLINE = os.environ.get("LLM_OFFLINE") == "1"
MAX_TOKENS = int(os.environ.get("LLM_MAX_TOKENS", "1500"))
VERSION = os.environ.get("PROMPT_VERSION", "v3")     # v3 = the prompt behind the rare-disease results


def pick_cases(e, which):
    demo = {x["case"] for x in json.loads((ROOT / "configs/demo_cases.json").read_text())["cases"]}
    if which == "demo":
        byid = {c.case_id: c for c in e.cases}
        return [byid[x] for x in sorted(demo) if x in byid]
    if which == "notes":
        from onco.reader import case_from_text
        return [case_from_text(p.read_text(encoding="utf-8"), p.stem) for p in sorted((ROOT / "examples").glob("*.txt"))]
    if which == "fresh2":
        # never used to design the checks: held-out patients 7-9 of each syndrome, plus the first ranker-development
        # patient of each syndrome (used to tune the ranking, not the checks); the app's examples are left out
        examples = {json.loads(p.read_text()).get("case_id") for p in (ROOT / "examples/published").glob("*.json")}
        seen, out = Counter(), []
        for split, kind, c in pool(e):
            if not kind.startswith("cps") or c.case_id in demo or c.case_id in examples:
                continue
            seen[(split, c.truth[0])] += 1
            n = seen[(split, c.truth[0])]
            if (split == "held" and 6 < n <= 9) or (split == "dev" and n == 1):
                out.append(c)
        return out
    lo, hi = (0, 3) if which == "dev" else (3, 6)       # same patients as scripts/adversarial_onco.py
    seen, out = Counter(), []
    for split, kind, c in pool(e):
        if split == "held" and kind.startswith("cps") and c.case_id not in demo:
            seen[c.truth[0]] += 1
            if lo < seen[c.truth[0]] <= hi:
                out.append(c)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--set", choices=["fresh", "fresh2", "dev", "demo", "notes"], default="fresh")
    p.add_argument("--top", type=int, default=2, help="explain the top N ranker diseases of each case")
    p.add_argument("--out", default="results/llm_onco")
    a = p.parse_args()

    e = Engine()
    r = e.r
    llm = MedGemma(MODEL, ENDPOINT, max_new_tokens=MAX_TOKENS, timeout=300, cache_dir=str(ROOT / "results/llm_cache"),
                   extra={"response_format": {"type": "json_object"}}, offline=OFFLINE)
    cases = pick_cases(e, a.set)
    rows, stats, by_check = [], Counter(), Counter()
    t0 = time.time()
    for c in cases:
        ex, bare = c.leak, replace(c, genes=[])
        ranking = r.score(bare, ex)
        top = ranking.top(a.top)
        for rank, (d, prob) in enumerate(top, 1):
            pack = g4.build_pack(r, bare, d, ex)
            make_prompt = {"v1": hb_grounding.make_prompt, "v2": hb_grounding.make_prompt_v2,
                           "v3": hb_grounding.make_prompt_v3,
                           "v4": hb_grounding.make_prompt_v4}[VERSION]
            raw = llm.chat(make_prompt(r, d, prob, pack, None))
            trace = hb_grounding.parse_trace(raw)
            trace.pop("vs_runner_up", None)          # the oncology pack has no runner-up comparison items
            n = sum(len(v) for v in trace.values())
            stats["explanations"] += 1
            stats["no usable reply"] += n == 0
            genes = sorted(r.db.disease_genes.get(d, ()))
            kept, removed = g4.check_trace(trace, pack, r, bare, [r.db.names[d]], ex, genes)
            ev = lambda s: {i: (pack[i].text if i in pack else "(this ID is not in the evidence)") for i in g4.cites(s)}
            for sec, v in kept.items():
                for x in v:
                    rows.append({"case": c.case_id, "truth": c.truth, "disease": d, "disease_name": r.db.names[d],
                                 "rank": rank, "section": sec, "text": x["text"], "ok": True, "grade": x["grade"],
                                 "reason": "", "evidence": ev(x["text"])})
            for x in removed:
                by_check[x["reason"].split(":")[0]] += 1
                rows.append({"case": c.case_id, "truth": c.truth, "disease": d, "disease_name": r.db.names[d],
                             "rank": rank, "section": x["section"], "text": x["text"], "ok": False, "grade": "",
                             "reason": x["reason"], "evidence": ev(x["text"])})
            stats["written"] += n
            stats["removed"] += len(removed)
            print(f"{c.case_id}: #{rank} {r.db.names[d]} | written {n}, removed {len(removed)}", flush=True)

    slug = re.sub(r"[^A-Za-z0-9.]+", "-", MODEL).strip("-")
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    for i, x in enumerate(rows, 1):
        x["id"] = f"S{i:04d}"
    base = out / f"{a.set}_{slug}_{VERSION}"
    with open(f"{base}.jsonl", "w") as f:
        for x in rows:
            f.write(json.dumps(x) + "\n")
    # blind sheet: random order, no check result; label = S (supported by the cited evidence) or U (not supported)
    sheet = rows[:]
    random.Random(0).shuffle(sheet)
    with open(f"{base}_labels.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "disease", "sentence", "cited evidence", "label (S/U)", "note"])
        for x in sheet:
            w.writerow([x["id"], x["disease_name"], x["text"],
                        "\n".join(f"[{k}] {v}" for k, v in x["evidence"].items()), "", ""])
    W = stats["written"] or 1
    print(f"\nmodel {MODEL} | prompt {VERSION} | {a.set} set | {len(cases)} cases, {stats['explanations']} explanations in "
          f"{time.time() - t0:.0f}s | no usable reply: {stats['no usable reply']}")
    print(f"sentences written {stats['written']}, kept {stats['written'] - stats['removed']}, removed "
          f"{stats['removed']} ({stats['removed'] / W:.1%})")
    print("removed by check:", dict(by_check))
    print(f"wrote {base}.jsonl and {base}_labels.csv")
    if llm.missed:
        print(f"{llm.missed} replies missing from the cache (offline mode)")


if __name__ == "__main__":
    main()
