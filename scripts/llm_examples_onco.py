"""Model-written explanations for the demo app's examples, shown in the app next to the template ones.

    python scripts/llm_examples_onco.py prompts       # here: the examples' top 3 diseases -> results/llm_onco/examples_prompts.jsonl
    python scripts/llm_examples_onco.py run           # on Sol (scripts/sol_llm_onco.sh): prompts -> model replies
         -> results/llm_onco/examples_<model>.jsonl

The app checks the replies with the current Part 4 checks when it shows them, so nothing here is checked.
Settings for run (environment): LLM_MODEL, LLM_ENDPOINT, LLM_MAX_TOKENS, LLM_OFFLINE, as in llm_part4_onco.py.
"""
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PROMPTS = ROOT / "results/llm_onco/examples_prompts.jsonl"
TOP = 3


def prompts():
    import grounding as hb_grounding
    from dataclasses import replace
    from onco import part4
    from onco.headless import example_spec, load_app
    app = load_app()
    analyse = getattr(app["analyse"], "__wrapped__", app["analyse"])
    e = app["engine"]()
    rows = []
    for path in app["ONCOLOGY_EXAMPLES"]:
        spec = example_spec(path)
        sj = json.dumps(spec, sort_keys=True)
        a = analyse(sj)
        c = app["build_case"](spec)[0]
        bare = replace(c, genes=[])
        for d in a["combined"][:TOP]:
            pack = part4.build_pack(e.r, bare, d["id"], c.leak)
            rows.append({"example": path, "disease": d["id"], "name": d["name"], "probability": d["probability"],
                         "prompt": hb_grounding.make_prompt_v3(e.r, d["id"], d["probability"], pack, None),
                         "pack": {k: v.text for k, v in pack.items()}})
        print(f"{path}: {[d['name'] for d in a['combined'][:TOP]]}", flush=True)
    PROMPTS.parent.mkdir(parents=True, exist_ok=True)
    PROMPTS.write_text("".join(json.dumps(x) + "\n" for x in rows))
    print(f"wrote {len(rows)} prompts to {PROMPTS}")


def run():
    import grounding as hb_grounding
    from hoofbeats.llm import MedGemma
    model = os.environ.get("LLM_MODEL", "Qwen/Qwen2.5-7B-Instruct")
    llm = MedGemma(model, os.environ.get("LLM_ENDPOINT", "http://127.0.0.1:8000/v1/chat/completions"),
                   max_new_tokens=int(os.environ.get("LLM_MAX_TOKENS", "1500")), timeout=300,
                   cache_dir=str(ROOT / "results/llm_cache"), extra={"response_format": {"type": "json_object"}},
                   offline=os.environ.get("LLM_OFFLINE") == "1")
    out, empty = [], 0
    for x in (json.loads(l) for l in PROMPTS.read_text().splitlines() if l.strip()):
        trace = hb_grounding.parse_trace(llm.chat(x["prompt"]))
        trace.pop("vs_runner_up", None)
        empty += not any(trace.values())
        out.append({"example": x["example"], "disease": x["disease"], "model": model, "prompt_version": "v3",
                    "trace": trace, "pack": x["pack"]})
        print(f"{x['example']}: {x['name']} | {sum(len(v) for v in trace.values())} sentences", flush=True)
    slug = re.sub(r"[^A-Za-z0-9.]+", "-", model).strip("-")
    dst = ROOT / f"results/llm_onco/examples_{slug}.jsonl"
    dst.write_text("".join(json.dumps(x) + "\n" for x in out))
    print(f"\n{len(out)} explanations, {empty} without a usable reply; wrote {dst}")


if __name__ == "__main__":
    {"prompts": prompts, "run": run}[(sys.argv[1:] or ["run"])[0]]()
