from __future__ import annotations

import argparse
import json
from pathlib import Path

TEMPLATE = Path(__file__).with_name("templates") / "review.html"


def page(cases: list[dict], path, title=None, results="results"):
    data = {"title": title, "cases": cases}
    ev = Path(results, "evaluation.json")
    if ev.exists():
        js = json.loads(ev.read_text(encoding="utf-8"))
        flag = js["held referral"]
        top = lambda rows, m: next(r for r in rows if r[0] == m)
        cut = lambda s: s.split(" (")[0]
        groups = [k for k in js if k.startswith("held ") and k != "held referral"]
        both = "referral, tiers 1 and 2"
        data["figures"] = [
            {"value": cut(flag[f"{both}: sensitivity, CPS patients"]) + "%", "label": "held-out CPS patients referred "
             f"(tier 1 alone: {cut(flag['referral, tier 1 (a criterion): sensitivity, CPS patients'])}%; specificity "
             f"{cut(flag[f'{both}: specificity, other tumour patients'])}% against other tumour patients)"},
            {"value": cut(flag["causal gene in panel (families)"]) + "%", "label": "of CPS patients have the causal gene among the "
             f"suggested genes (median {flag['median panel size (families)']})"}]
        names = {"cps": "CPS, no tumour reported", "cps + tumour": "CPS, tumour reported", "other + tumour": "other tumour patients"}
        data["evaluation"] = {"groups": [names.get(g[5:], g[5:]) for g in groups], "rows": [
            [m] + [f"{cut(top(js[g], m)[1])} / {cut(top(js[g], m)[2])}" for g in groups]
            for m in ("ranker", "combined", "ranker + gene", "combined + gene")]}
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(TEMPLATE.read_text(encoding="utf-8").replace("__DATA__", json.dumps(data).replace("</", "<\\/")))
    print("wrote", path)


def main(argv=None):
    p = argparse.ArgumentParser(prog="onco", description="Phenotype-first screening for cancer predisposition syndromes")
    p.add_argument("--kb", default="data/kb")
    p.add_argument("--library", default="data/phenopacket-store")
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download", help="HPO files and Phenopacket Store")
    d.add_argument("--dest", default="data")
    d.add_argument("--latest", action="store_true", help="latest releases instead of the ones the results use")
    a = sub.add_parser("assess", help="assess patient files (phenopacket or profile JSON)")
    a.add_argument("files", nargs="+")
    a.add_argument("--json")
    a.add_argument("--html")
    n = sub.add_parser("note", help="assess clinical notes (plain text), read by the hoofbeats rules reader")
    n.add_argument("files", nargs="+")
    n.add_argument("--json")
    n.add_argument("--html")
    sub.add_parser("evaluate", help="held-out oncology evaluation").add_argument("--out", default="results")
    q = sub.add_parser("tp53", help="NCI TP53 database carriers: Li-Fraumeni ranking with and without the new evidence")
    q.add_argument("csv", help="GermlineDownload csv from tp53.cancer.gov")
    q.add_argument("--half", choices=["dev", "test", "all"], default="test")
    q.add_argument("--out", default="results")
    t = sub.add_parser("notes", help="case-report notes from the parent repo (dev half), read by the hoofbeats reader")
    t.add_argument("--data", help="folder with pmc_selected.jsonl and multicare_selected.jsonl "
                                  "(default: data/cancer_sets of the hoofbeats repo)")
    t.add_argument("--half", choices=["dev", "test", "fresh", "fresh2", "fresh3"], default="dev",
                   help="fresh, fresh2 ...: the <source>_<half>.jsonl notes from eval_cancer_sets.py filter --fresh "
                        "[--tag fresh2], each run once")
    t.add_argument("--again", action="store_true", help="rerun the fresh set (recorded)")
    t.add_argument("--out", default="results")
    t.add_argument("--limit", type=int)
    t.add_argument("--tune", nargs="+", metavar="EVIDENCE", help="tune these evidence weights on dev (e.g. tumour_age)")
    b = sub.add_parser("ablation", help="referral signals one at a time, from a saved notes_<half>_cases.csv (no rescoring)")
    b.add_argument("csv")
    u = sub.add_parser("numbers", help="every quoted number from the saved results: results/numbers.md, .json, .tex")
    u.add_argument("--results", default="results")
    u.add_argument("--readme", help="also fill the <!-- numbers:NAME --> tables of this README")
    v = sub.add_parser("review", help="analyses for the paper review: operating points against the language model, "
                                      "false referrals, target families in other reports, the relative screen")
    v.add_argument("--data", help="folder with the fresh notes (pmc_fresh.jsonl, multicare_fresh.jsonl); without it, "
                                  "only the saved results are used")
    v.add_argument("--half", default="fresh")
    v.add_argument("--out", default="results")
    v.add_argument("--score-annotation", metavar="CSV", help="score a filled results/reader_annotation.csv")
    m = sub.add_parser("demo", help="assess the reviewed published cases and build the review page")
    m.add_argument("--cases", default="configs/demo_cases.json")
    m.add_argument("--out", default="results")
    a = p.parse_args(argv)
    if a.cmd == "download":
        from .cases import download
        return download(a.dest, a.latest)
    if a.cmd == "ablation":
        import pandas as pd
        from .notes import ablation_section
        md = "\n\n".join([f"# Referral ablation ({Path(a.csv).name})"] + ablation_section(pd.read_csv(a.csv)))
        Path(a.csv).with_name(Path(a.csv).stem.replace("_cases", "") + "_ablation.md").write_text(md + "\n")
        return print(md)
    if a.cmd == "review" and (a.score_annotation or not a.data):
        from .review import run as run_review, score_annotation
        if a.score_annotation:
            return print(json.dumps(score_annotation(a.score_annotation), indent=1))
        run_review(None, None, a.out, a.half)
        return
    if a.cmd == "numbers":
        from .numbers import write
        write(a.results, a.readme)
        return
    from .engine import Engine, text
    e = Engine(a.kb, a.library)
    if a.cmd == "note":
        from .reader import case_from_text
        res = []
        for f in a.files:
            res.append(e.assess(case_from_text(Path(f).read_text(encoding="utf-8"), Path(f).stem, obo=Path(a.kb, "hp.obo"))))
            print(text(res[-1]) + "\n")
        if a.json:
            Path(a.json).write_text(json.dumps(res, indent=1))
        if a.html:
            page(res, a.html)
    elif a.cmd == "assess":
        from .cases import read_case
        res = []
        for f in a.files:
            res.append(e.assess(read_case(f, e.ont)))
            print(text(res[-1]) + "\n")
        if a.json:
            Path(a.json).write_text(json.dumps(res, indent=1))
        if a.html:
            page(res, a.html)
    elif a.cmd == "notes":
        from .notes import run, tune
        from .reader import _hoofbeats
        _hoofbeats()
        import hoofbeats
        folder = a.data or Path(hoofbeats.__file__).resolve().parents[1] / "data" / "cancer_sets"
        if a.tune:
            from .evaluate import table
            df, best = tune(e, folder, a.tune, a.half, str(Path(a.kb, "hp.obo")), a.limit)
            md = f"# Evidence weights on the dev notes\n\n{table(list(df.columns), df.values.tolist())}\n\nBest: {best}\n"
            Path(a.out).mkdir(parents=True, exist_ok=True)
            Path(a.out, "notes_tuning.md").write_text(md)
            print(md)
        else:
            run(e, folder, a.half, a.out, str(Path(a.kb, "hp.obo")), a.limit, again=a.again)
    elif a.cmd == "tp53":
        from .tp53 import run as run_tp53
        run_tp53(e, a.csv, a.half, a.out)
    elif a.cmd == "evaluate":
        from .evaluate import run
        run(e, a.out)
    elif a.cmd == "review":
        from .review import run as run_review
        run_review(e, a.data, a.out, a.half)
    else:
        spec, byid = json.loads(Path(a.cases).read_text(encoding="utf-8")), {c.case_id: c for c in e.cases}
        res = []
        for x in spec["cases"]:
            res.append({**e.assess(byid[x["case"]]), **{k: x[k] for k in ("verdict", "note", "bad") if k in x}})
            print(text(res[-1]) + "\n")
        Path(a.out).mkdir(parents=True, exist_ok=True)
        Path(a.out, "demo.json").write_text(json.dumps(res, indent=1))
        page(res, Path(a.out, "review.html"), spec.get("title"), a.out)


if __name__ == "__main__":
    main()
