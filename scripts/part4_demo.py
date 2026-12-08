"""Part 4 on the oncology demo: grounded explanations, leakage check and a quick planted-error test.

    python scripts/part4_demo.py                      # example patient + the six demo cases
    python scripts/part4_demo.py --top 5 --out results/part4.json
"""
import argparse
import json
import re
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from onco import part4 as g          # noqa: E402
from onco.cases import read_case     # noqa: E402
from onco.engine import Engine       # noqa: E402


def plant(s, item, r):
    """Wrong versions of one correct sentence; each should be removed by a check."""
    out = []
    pct = re.search(r"~(\d+)%", s)
    if pct:
        out.append(("wrong frequency", s.replace(f"~{pct.group(1)}%", f"~{(int(pct.group(1)) + 23) % 100}%")))
    lr = re.search(r"LR (\d+\.\d+)", s)
    if lr:
        out.append(("wrong LR", s.replace(f"LR {lr.group(1)}", f"LR {float(lr.group(1)) * 3:.2f}")))
    if item.via:
        out.append(("broader term dropped", s.replace(f"'{r.ont.name(item.via)}', the broader HPO term it falls under",
                                                       "this")))
    out.append(("risk wording", s.replace(". [", ", which is a lifetime risk. [", 1)))
    out.append(("certainty", s.replace(". [", "; this confirms the diagnosis. [", 1)))
    out.append(("no citation", g.strip_cites(s).strip()))
    out.append(("unknown citation", re.sub(r"\[[^\]]*\]", "[K99]", s)))
    if item.status == "present":
        name = r.ont.name(item.hpo_id)
        out.append(("finding negated", s.replace(f"Has '{name}'", f"Does not have '{name}'", 1)))
    return [(k, x) for k, x in out if x != s]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("files", nargs="*", default=["examples/patient.json"])
    p.add_argument("--cases", default="configs/demo_cases.json")
    p.add_argument("--top", type=int, default=3)
    p.add_argument("--out", default="results/part4.json")
    a = p.parse_args()
    e = Engine()
    r, byid = e.r, {c.case_id: c for c in e.cases}
    cases = [read_case(f, e.ont) for f in a.files]
    cases += [byid[x["case"]] for x in json.loads(Path(a.cases).read_text())["cases"] if x["case"] in byid]

    out, tally = [], {"shown": 0, "removed": 0, "via": 0, "leaked": 0, "planted": 0, "caught": 0}
    by_kind = {}
    for c in cases:
        ex, bare = c.leak, replace(c, genes=[])
        top = [d for d, _ in r.score(bare, ex).top(a.top)]
        print(f"\n=== {c.case_id}")
        for d in top:
            res = g.explain(r, bare, d, ex)
            pack = {k: g.Item(**v) for k, v in res["pack"].items()}
            print(f"  {res['name']} ({d})")
            for sec, rows in res["kept"].items():
                for row in rows:
                    tally["shown"] += 1
                    ids = g.cites(row["text"])
                    tally["via"] += any(pack[i].via for i in ids)
                    tally["leaked"] += any(set(pack[i].refs) & ex for i in ids)
                    print(f"    [{row['grade']}] {row['text']}")
                    item = next((pack[i] for i in ids if pack[i].kind == "knowledge"), None)
                    for kind, bad in plant(row["text"], item, r) if item else []:
                        caught = not g.check_sentence(bad, pack, r, bare, [res["name"]], sec, ex)["ok"]
                        tally["planted"] += 1
                        tally["caught"] += caught
                        k = by_kind.setdefault(kind, [0, 0])
                        k[0] += 1
                        k[1] += caught
            for row in res["removed"]:
                tally["removed"] += 1
                print(f"    REMOVED ({row['reason']}): {row['text']}")
            out.append({"case": c.case_id, **{k: v for k, v in res.items() if k != "pack"}})

    print("\n=== summary")
    print(f"sentences shown {tally['shown']}, removed {tally['removed']}, "
          f"resting on a broader HPO term {tally['via']}, citing the case's own paper {tally['leaked']}")
    print(f"planted errors caught {tally['caught']}/{tally['planted']}")
    for k, (n, c) in sorted(by_kind.items()):
        print(f"  {k}: {c}/{n}")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps({"summary": tally, "planted_by_kind": by_kind, "cases": out}, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
