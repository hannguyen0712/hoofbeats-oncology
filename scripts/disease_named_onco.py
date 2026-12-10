"""How often a model run names the disease in its "supports" sentences, for immunodeficiency diseases and for the rest.

The label review found one model leaving 'Immunodeficiency 124' out of its supports sentences while naming other
diseases. Run on a v3 file and on the matching v4 file (PROMPT_VERSION=v4) to compare:

    python scripts/disease_named_onco.py results/llm_onco/fresh2_microsoft-Phi-3.5-mini-instruct_v3.jsonl \
        results/llm_onco/fresh2_microsoft-Phi-3.5-mini-instruct_v4.jsonl
"""
import json
import re
import sys


def general(name):
    # 'Immunodeficiency 124, severe combined' -> 'immunodeficiency 124'; 'Carney complex, type 1' -> 'carney complex'
    n = name.lower().split(",")[0]
    return re.sub(r"\s*(?:type\s+)?\d+\w*$", "", n).strip() or n


def named(text, name):
    t = text.lower()
    return name.lower() in t or general(name) in t


def main(paths):
    for path in paths:
        rows = [json.loads(x) for x in open(path, encoding="utf-8")]
        out = {}
        for x in rows:
            if x.get("section") != "supports":
                continue
            group = "immunodeficiency" if "immunodeficiency" in x["disease_name"].lower() else "other"
            n, k = out.get(group, (0, 0))
            out[group] = (n + 1, k + named(x["text"], x["disease_name"]))
        print(path)
        for group, (n, k) in sorted(out.items()):
            print(f"  {group}: disease named in {k}/{n} supports sentences")


if __name__ == "__main__":
    main(sys.argv[1:])
