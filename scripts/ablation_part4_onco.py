"""Which Part 4 check does the work: each check switched off in turn (no new model runs; onco/part4.py unchanged).

    python scripts/ablation_part4_onco.py                 # all sets, then results/ablation_part4_onco.md and .json
    python scripts/ablation_part4_onco.py --part 0 2      # sets 0 and 2 only (results/ablation_parts/), to run in parallel
    python scripts/ablation_part4_onco.py --table         # combine the parts into the table

Data: the two planted-error sets (results/adversarial_onco*.jsonl, 'should' = kept / removed) and the labelled fresh
model sentences (Qwen and Phi, main labels; S = should be kept, U = should be removed). fresh2 is not used, so it stays
held out. For each check: the wrong sentences it is the first to catch with every check on, the wrong sentences only
it catches, and, with it switched off, how many wrong sentences are shown and how many correct ones are removed.

A check is switched off by running a copy of onco/part4.py, made here, in which that check never fails a sentence;
'repair' switches off the repair step (spelling, re-pointing or dropping a citation).
"""
import ast
import csv
import json
import sys
import types
from collections import Counter
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from onco.engine import Engine                 # noqa: E402

# each failure in check_sentence, by its reason, grouped into the checks a reader would name
CHECKS = {
    "Citation exists (V1)": ["V1: no citation", "not in the evidence\"}"],
    "Own paper excluded (V7)": ["V7:"],
    "Section matches (V5)": ["V5:"],
    "Present / absent as recorded (V2)": ["no longer in the record", "is absent but the sentence", "is present but the sentence"],
    "Not recorded is not absent (V2)": ["not recorded, but the sentence does not say so", "only not recorded"],
    "Cited finding named (V3)": ["does not name the finding"],
    "Broader term kept (V3)": ["claims a broader HPO term", "drops the broader term"],
    "No finding nothing cited is about (V3)": ["which no cited item is about"],
    "Numbers match (V4)": ["V4:"],
    "No overclaim or guess (V6)": ["claims more than the evidence"],
    "Disease link cites knowledge (V6)": ["links a finding to the disease"],
    "No other disease (V6)": ["names another disease"],
    "No risk wording (V6)": ["states a risk"],
    "No uncited tumour (V6)": ["names a tumour"],
    "Gene belongs to disease (V8)": ["V8:"],
}


def check_of(reason):
    for name, keys in CHECKS.items():
        if any(k.rstrip('"}') in reason for k in keys):
            return name
    return "other"


def ablatable():
    """A copy of onco.part4 whose checks can be switched off through its SKIP set."""
    src = (ROOT / "onco/part4.py").read_text(encoding="utf-8")
    out, n = [], 0
    for line in src.splitlines():
        s = line.strip()
        if s.startswith('return {"ok": False, "reason"'):
            name = check_of(s)
            assert name != "other", s
            line = line.replace("return {", f"if {name!r} not in SKIP: return {{", 1)
            n += 1
        out.append(line)
    text = "\n".join(out).replace("fixed, notes = (s, []) if res[\"ok\"] else repair(s, pack, r)",
                                  "fixed, notes = (s, []) if res[\"ok\"] or \"repair\" in SKIP else repair(s, pack, r)")
    # with 'Citation exists' off, an ID that is not in the evidence is ignored instead of failing the sentence
    text = text.replace("items = [pack[i] for i in ids]", "items = [pack[i] for i in ids if i in pack]")
    assert "\"repair\" in SKIP" in text and n == 23 and "ids if i in pack]" in text, n
    ast.parse(text)
    mod = types.ModuleType("part4_ablation")
    mod.__file__ = str(ROOT / "onco/part4.py")
    mod.SKIP = set()
    sys.modules["part4_ablation"] = mod
    exec(compile(text, "part4_ablation", "exec"), mod.__dict__)
    return mod


def labels(path):
    with open(path, encoding="utf-8") as f:
        return {r["id"]: r["label (S/U)"].strip().upper()[:1] for r in csv.DictReader(f)
                if r.get("label (S/U)", "").strip().upper()[:1] in ("S", "U")}


def datasets():
    out = {}
    for name, f in (("planted, development", "results/adversarial_onco.jsonl"),
                    ("planted, fresh", "results/adversarial_onco_fresh.jsonl")):
        rows = [json.loads(x) for x in (ROOT / f).read_text().splitlines() if x.strip()]
        out[name] = [dict(case=x["case"], disease=x["disease"], section=x["section"], text=x["text"],
                          wrong=x["should"] == "removed") for x in rows]
    for name, f, lab in (("Qwen2.5-7B, fresh (labelled)", "fresh_Qwen-Qwen2.5-7B-Instruct_v3.jsonl", "labels_main.csv"),
                         ("Phi-3.5-mini, fresh (labelled)", "fresh_microsoft-Phi-3.5-mini-instruct_v3.jsonl",
                          "phi_labels_main.csv")):
        rows = [json.loads(x) for x in (ROOT / "results/llm_onco" / f).read_text().splitlines() if x.strip()]
        lab = labels(ROOT / "results/llm_onco/labels" / lab)
        out[name] = [dict(case=x["case"], disease=x["disease"], section=x["section"], text=x["text"],
                          wrong=lab[x["id"]] == "U") for x in rows if x["id"] in lab]
    return out


def main(parts=None, table_only=False):
    parts_dir = ROOT / "results/ablation_parts"
    if table_only:
        report = {}
        for f in sorted(parts_dir.glob("*.json")):
            report.update(json.loads(f.read_text()))
        order = [n for n in ("planted, development", "planted, fresh", "Qwen2.5-7B, fresh (labelled)",
                             "Phi-3.5-mini, fresh (labelled)") if n in report]
        return write_table({n: report[n] for n in order})
    e = Engine(log=lambda *a: None)
    r, g4 = e.r, ablatable()
    cases = {c.case_id: c for c in e.cases}
    data = datasets()
    if parts is not None:
        data = {k: v for i, (k, v) in enumerate(data.items()) if i in parts}
    packs = {}

    def shown(x):
        c = cases[x["case"]]
        key = (x["case"], x["disease"])
        if key not in packs:
            bare = replace(c, genes=[])
            packs[key] = (bare, g4.build_pack(r, bare, x["disease"], c.leak))
        bare, pack = packs[key]
        kept, removed = g4.check_trace({x["section"]: [x["text"]]}, pack, r, bare, [r.db.names[x["disease"]]], c.leak,
                                       sorted(r.db.disease_genes.get(x["disease"], ())))
        return (True, "") if any(kept.values()) else (False, removed[0]["reason"])

    report, table = {}, []
    configs = [("all checks", set())] + [(f"without: {k}", {k}) for k in CHECKS] + [("without: repair", {"repair"})]
    for dname, rows in data.items():
        res = {}
        for label, skip in configs:
            g4.SKIP = set(skip)
            res[label] = [shown(x) for x in rows]
        full = res["all checks"]
        first = Counter(check_of(why) for (ok, why), x in zip(full, rows) if x["wrong"] and not ok)
        rep = {"n": len(rows), "wrong": sum(x["wrong"] for x in rows), "checks": {}}
        for label, skip in configs:
            got = res[label]
            slip = sum(ok and x["wrong"] for (ok, _), x in zip(got, rows))
            lost = sum((not ok) and not x["wrong"] for (ok, _), x in zip(got, rows))
            only = sum(x["wrong"] and not a[0] and b[0] for a, b, x in zip(full, got, rows))
            name = label.replace("without: ", "")
            rep["checks"][name] = {"wrong shown": slip, "correct removed": lost, "caught first": first.get(name, 0),
                                   "caught only by it": only}
        report[dname] = rep
        print(dname, rep["checks"]["all checks"], flush=True)
    if parts is not None:
        parts_dir.mkdir(exist_ok=True)
        (parts_dir / ("part_" + "_".join(map(str, parts)) + ".json")).write_text(json.dumps(report, indent=1))
        return
    write_table(report)


def write_table(report):
    configs = [("all checks", set())] + [(f"without: {k}", {k}) for k in CHECKS] + [("without: repair", {"repair"})]
    (ROOT / "results/ablation_part4_onco.json").write_text(json.dumps(report, indent=1))

    names = list(report)
    lines = ["# Part 4 checks, one at a time (onco)", "",
             "Each check switched off in turn (`python scripts/ablation_part4_onco.py`). Cells: **wrong sentences shown** "
             "with that check off (all checks on: first row), and in brackets the wrong sentences only that check catches. "
             "Planted sets: sentences made wrong on purpose (results/adversarial_onco*.md). Labelled: model sentences "
             "labelled S/U by the main labeller (fresh set; fresh2 is not used here).", "",
             "| check | " + " | ".join(f"{n} ({report[n]['wrong']} wrong of {report[n]['n']})" for n in names) + " |",
             "|---|" + "---|" * len(names)]
    for label, _ in configs:
        name = label.replace("without: ", "")
        cells = []
        for n in names:
            c = report[n]["checks"][name]
            cells.append(f"{c['wrong shown']}" + ("" if name == "all checks" else f" ({c['caught only by it']})")
                         + (f", {c['correct removed']} correct removed" if c["correct removed"] else ""))
        lines.append(f"| {name if name != 'all checks' else '**all checks on**'} | " + " | ".join(cells) + " |")
    lines += ["", "Reading it: a check whose bracket is 0 can still be the first to catch errors (second table); without it, "
              "another check catches them, so the checks back each other up. In the repair row, 'correct removed' are "
              "sentences the repair fixes (a spelling slip, a wrong or extra citation) that would otherwise be hidden. "
              "Labels are of the sentences as written, so a repaired sentence keeps the label of its original wording.",
              "", "Wrong sentences each check is the first to catch, with every check on:", "",
              "| check | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for k in CHECKS:
        lines.append(f"| {k} | " + " | ".join(str(report[n]["checks"][k]["caught first"]) for n in names) + " |")
    (ROOT / "results/ablation_part4_onco.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))



if __name__ == "__main__":
    a = sys.argv[1:]
    if "--table" in a:
        main(table_only=True)
    elif "--part" in a:
        main(parts=[int(x) for x in a[a.index("--part") + 1:]])
    else:
        main()
