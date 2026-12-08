"""Rerun the Part 4 checks on saved model sentences (no model calls), keeping their IDs so labels still apply.

    python scripts/recheck_part4_onco.py results/llm_onco/fresh_Qwen-Qwen2.5-7B-Instruct_v3.jsonl

Writes <name>_recheck.jsonl next to it and prints what changed.
"""
import json
import sys
from collections import Counter
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from onco import part4 as g4                   # noqa: E402
from onco.engine import Engine                 # noqa: E402
from llm_part4_onco import pick_cases          # noqa: E402


def main():
    src = Path(sys.argv[1])
    rows = [json.loads(x) for x in src.read_text().splitlines() if x.strip()]
    e = Engine()
    r = e.r
    which = src.name.split("_")[0]
    cases = {c.case_id: c for c in pick_cases(e, which)}
    out, moved = [], Counter()
    for x in rows:
        c = cases[x["case"]]
        bare = replace(c, genes=[])
        pack = g4.build_pack(r, bare, x["disease"], c.leak)
        genes = sorted(r.db.disease_genes.get(x["disease"], ()))
        kept, removed = g4.check_trace({x["section"]: [x["text"]]}, pack, r, bare, [x["disease_name"]], c.leak, genes)
        k = [v for vs in kept.values() for v in vs]
        y = dict(x, ok=bool(k), reason=removed[0]["reason"] if removed else "",
                 grade=k[0]["grade"] if k else "", shown_text=k[0]["text"] if k else "",
                 repaired=k[0].get("repaired", []) if k else [])
        if y["ok"] != x["ok"]:
            moved[("kept" if y["ok"] else "removed") + " now"] += 1
            print(f"{x['id']}: {'removed -> kept' if y['ok'] else 'kept -> removed'} | "
                  f"{'; '.join(y['repaired']) or y['reason']} | {x['text'][:90]}")
        out.append(y)
    dst = src.with_name(src.stem + "_recheck.jsonl")
    dst.write_text("".join(json.dumps(y) + "\n" for y in out))
    print(f"\n{len(out)} sentences: kept {sum(y['ok'] for y in out)}, removed {sum(not y['ok'] for y in out)}; "
          f"changed: {dict(moved)}\nwrote {dst}")


if __name__ == "__main__":
    main()
