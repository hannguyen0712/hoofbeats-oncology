"""How long the system takes: start-up, one patient end to end, and the Part 4 checks per sentence.

    python scripts/speed_onco.py        # writes results/speed_onco.md

One patient = what the app runs after 'Find likely diagnoses': ranking, calibration, referral rules, next tests and
the checked explanations of the top diseases (Engine.assess), for each published example. The checks are timed on
the planted fresh set (results/adversarial_onco_fresh.jsonl), evidence built once per patient and disease.
"""
import json
import os
import platform
import statistics
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from onco import part4                              # noqa: E402
from onco.engine import Engine                      # noqa: E402
from onco.headless import example_spec              # noqa: E402


def cpu():
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def main():
    t0 = time.perf_counter()
    e = Engine(log=lambda *a: None)
    start = time.perf_counter() - t0
    r, byid = e.r, {c.case_id: c for c in e.cases}

    # one patient end to end, per published example (first run of each, then a second run)
    rows = []
    for p in sorted((ROOT / "examples/published").glob("*.json")):
        spec = example_spec(str(p.relative_to(ROOT)))
        c = byid.get(spec["case_id"])
        if c is None:
            continue
        times = []
        for _ in range(2):
            t = time.perf_counter()
            e.assess(c)
            times.append(time.perf_counter() - t)
        rows.append((p.stem.replace("_", " "), len(r.terms(c)), times[0], times[1]))

    # the checks alone, per sentence
    sents = [json.loads(x) for x in (ROOT / "results/adversarial_onco_fresh.jsonl").read_text().splitlines() if x.strip()]
    packs, per = {}, []
    for x in sents:
        c = byid[x["case"]]
        key = (x["case"], x["disease"])
        if key not in packs:
            bare = replace(c, genes=[])
            packs[key] = (bare, part4.build_pack(r, bare, x["disease"], c.leak))
        bare, pack = packs[key]
        t = time.perf_counter()
        part4.check_trace({x["section"]: [x["text"]]}, pack, r, bare, [r.db.names[x["disease"]]], c.leak,
                          sorted(r.db.disease_genes.get(x["disease"], ())))
        per.append(time.perf_counter() - t)
    per_ms = sorted(1000 * v for v in per)

    first = [x[2] for x in rows]
    again = [x[3] for x in rows]
    lines = ["# Speed (onco)", "",
             f"Machine: {cpu()}, {os.cpu_count()} cores, Python {platform.python_version()} "
             f"(`python scripts/speed_onco.py`). One process, no GPU.", "",
             f"- Start-up (knowledge base, ontology, published patients, rankers): **{start:.1f} s**, once per server.",
             f"- One patient, end to end (ranking, referral rules, next tests, checked explanations of the top 8 "
             f"diseases): median **{statistics.median(first):.2f} s** on first run, {statistics.median(again):.2f} s "
             f"when run again (range {min(first):.2f}-{max(first):.2f} s, {len(rows)} published examples).",
             f"- Part 4 checks: median **{statistics.median(per_ms):.1f} ms** per sentence, 95th percentile "
             f"{per_ms[int(0.95 * (len(per_ms) - 1))]:.1f} ms ({len(per_ms)} sentences of the planted fresh set).", "",
             "| example | findings | first run (s) | again (s) |", "|---|---|---|---|"]
    lines += [f"| {n} | {k} | {a:.2f} | {b:.2f} |" for n, k, a, b in rows]
    (ROOT / "results/speed_onco.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
