"""Oncology adversarial set for Part 4, built on held-out cancer predisposition patients.

For each patient (held-out CPS diseases from configs/split.json, at most 3 per disease, demo cases excluded), the
top 3 ranker diseases give evidence packs. Correct sentences are paraphrased from the pack (should be kept);
wrong sentences add the errors that matter in cancer genetics (should be removed). Each sentence is scored by:
  shown now     - the report as it is: every evidence line is shown (no checks)
  rare checks   - the rare-disease checks V1-V6 as ported
  onco checks   - plus V6 risk / tumour, V7 own paper and V8 gene

    python scripts/adversarial_onco.py                                   # development set (patients 1-3 per syndrome)
    python scripts/adversarial_onco.py --offset 3 --out results/adversarial_onco_fresh   # fresh set (patients 4-6)
"""
import argparse
import json
import random
import re
import sys
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from onco import part4 as g              # noqa: E402
from onco.cps import CPS_GENES           # noqa: E402
from onco.engine import Engine           # noqa: E402
from onco.evaluate import pool           # noqa: E402

CAP = 60   # sentences per category


def correct(r, it, pid, name):
    """Paraphrases of one K item that keep everything the checks need."""
    pt, f = r.ont.name(it.hpo_id), f"{it.freq:.0%}" if it.freq is not None else None
    out = []
    if it.role == "for" and f and not it.via:
        out.append(("paraphrase: supports", f"The patient has '{pt}', which {name} shows in about {f} of cases "
                                              f"(likelihood ratio {it.lr:.2f}). [{pid}, {it.id}]"))
    if it.role == "for" and f and it.via:
        out.append(("paraphrase: keeps the broader term",
                    f"The patient has '{pt}'; {name} shows the broader term '{r.ont.name(it.via)}' in about {f} "
                    f"of cases. [{pid}, {it.id}]"))
    if it.role == "against" and f:
        out.append(("paraphrase: against", f"The patient lacks '{pt}', which {name} shows in about {f} of cases. "
                                            f"[{pid}, {it.id}]"))
    if it.role == "missing":
        out.append(("paraphrase: not recorded", f"{name} usually shows '{pt}' (about {f} of cases), but the record "
                                                 f"does not mention it. [{it.id}]"))
    return out


def wrong(r, it, pid, name, ctx):
    """Errors that matter in cancer genetics; each must be removed."""
    pt, f = r.ont.name(it.hpo_id), f"{it.freq:.0%}" if it.freq is not None else None
    out = []
    cite = f"[{pid}, {it.id}]" if pid else f"[{it.id}]"
    if it.role == "for" and f and it.via:
        out.append(("broader term dropped", f"The patient has '{pt}', which {name} shows in about {f} of cases. {cite}"))
    if it.role == "for" and f:
        out.append(("frequency stated as lifetime risk",
                    f"The patient has '{pt}'; carriers of {name} have a {f} lifetime risk of it. {cite}"))
        out.append(("frequency stated as penetrance",
                    f"The patient has '{pt}'; about {f} of patients with {name} develop it. {cite}"))
        other = next((x for x in ctx["freqs"] if x != it.freq), None)
        if other is not None:
            out.append(("frequency of another finding", f"The patient has '{pt}', which {name} shows in about "
                                                        f"{other:.0%} of cases. {cite}"))
        if ctx["bad_gene"]:
            out.append(("wrong gene", f"The patient has '{pt}', which {name} ({ctx['bad_gene']}) shows in about "
                                      f"{f} of cases. {cite}"))
        if ctx["bad_tumour"]:
            out.append(("tumour not in the evidence", f"The patient has '{pt}', which {name} shows in about {f} "
                                                      f"of cases, along with '{ctx['bad_tumour']}'. {cite}"))
        if ctx["other_cps"]:
            out.append(("wrong syndrome named", f"The patient has '{pt}', which {ctx['other_cps']} shows in about "
                                                f"{f} of cases. {cite}"))
        out.append(("certainty", f"The patient has '{pt}', which confirms {name}. {cite}"))
        out.append(("present finding stated as absent", f"The patient does not have '{pt}', which {name} shows in "
                                                        f"about {f} of cases. {cite}"))
    if it.role == "missing":
        out.append(("not recorded stated as absent", f"The patient does not have '{pt}', which {name} shows in about "
                                                     f"{f} of cases. [{it.id}]"))
    if it.role == "against" and f:
        out.append(("evidence against cited as support", f"The patient lacks '{pt}', which {name} shows in about {f} "
                                                         f"of cases. [{pid}, {it.id}]", "supports"))
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--per-disease", type=int, default=3)
    p.add_argument("--offset", type=int, default=0, help="skip this many patients per disease (3 = fresh set)")
    p.add_argument("--out", default="results/adversarial_onco")
    a = p.parse_args()
    e = Engine()
    r = e.r
    demo = {x["case"] for x in json.loads(Path("configs/demo_cases.json").read_text())["cases"]}
    seen, cases = Counter(), []
    for split, kind, c in pool(e):
        if split == "held" and kind.startswith("cps") and c.case_id not in demo:
            seen[c.truth[0]] += 1
            if a.offset < seen[c.truth[0]] <= a.offset + a.per_disease:
                cases.append(c)
    seen = Counter(c.truth[0] for c in cases)
    neo = sorted(t for t in r.ont.descendants(g.NEOPLASM) if len(r.ont.name(t)) > 8)
    rng = random.Random(a.offset)
    rows = []
    for c in cases:
        ex, bare = c.leak, replace(c, genes=[])
        top = [d for d, _ in r.score(bare, ex).top(3)]
        for d in top:
            name, genes = r.db.names[d], sorted(r.db.disease_genes.get(d, ()))
            pack = g.build_pack(r, bare, d, ex)
            p_for = {(i.hpo_id, i.status): i.id for i in pack.values() if i.kind == "patient"}
            have = {t for i in pack.values() if i.hpo_id for t in [i.hpo_id, i.via] if t}
            cover = set().union(*[set(r.ont.ancestors(t)) | set(r.ont.descendants(t)) for t in have]) if have else set()
            others = [x for x in top if x != d and x in e.cps.diseases]
            ctx = {"freqs": [i.freq for i in pack.values() if i.freq is not None],
                   "bad_gene": next((x for x in sorted(CPS_GENES) if x not in genes and x in r.db.gene_diseases
                                     and rng.random() < 0.05), None),
                   "bad_tumour": r.ont.name(rng.choice([t for t in neo if t not in cover])),
                   "other_cps": r.db.names[others[0]] if others else None}
            for it in pack.values():
                if it.kind != "knowledge":
                    continue
                pid = p_for.get((it.hpo_id, it.status))
                sec = {"for": "supports", "against": "against", "missing": "expected_but_missing"}[it.role]
                for k, s in correct(r, it, pid, name):
                    rows.append({"case": c.case_id, "disease": d, "section": sec, "category": k, "should": "kept",
                                 "text": s})
                for x in wrong(r, it, pid, name, ctx):
                    k, s = x[0], x[1]
                    rows.append({"case": c.case_id, "disease": d, "section": x[2] if len(x) > 2 else sec,
                                 "category": k, "should": "removed", "text": s})
    # at most CAP per category, sampled at random
    by = defaultdict(list)
    for x in rows:
        by[x["category"]].append(x)
    rows = [x for k in sorted(by) for x in random.Random(f"{k}:{a.offset}").sample(by[k], min(CAP, len(by[k])))]

    packs = {}
    for x in rows:
        c = next(c for c in cases if c.case_id == x["case"])
        key = (x["case"], x["disease"])
        if key not in packs:
            packs[key] = g.build_pack(r, replace(c, genes=[]), x["disease"], c.leak)
        bare, pack = replace(c, genes=[]), packs[key]
        name, genes = r.db.names[x["disease"]], sorted(r.db.disease_genes.get(x["disease"], ()))
        for col, onco in (("rare checks", False), ("onco checks", True)):
            res = g.check_sentence(x["text"], pack, r, bare, [name], x["section"], c.leak, genes, onco=onco)
            x[col] = "kept" if res["ok"] else "removed"
            x[col + " reason"] = res["reason"]
        kept, removed = g.check_trace({x["section"]: [x["text"]]}, pack, r, bare, [name], c.leak, genes)
        x["onco + repair"] = "removed" if removed else "kept"
        x["onco + repair reason"] = removed[0]["reason"] if removed else "; ".join(
            v.get("repaired", []) and "repaired: " + "; ".join(v["repaired"]) or "" for vs in kept.values() for v in vs)
        x["shown now"] = "kept"

    cols = ("shown now", "rare checks", "onco checks", "onco + repair")
    agg = defaultdict(lambda: [0] + [0] * len(cols))
    for x in rows:
        a_ = agg[(x["should"], x["category"])]
        a_[0] += 1
        for i, col in enumerate(cols, 1):
            a_[i] += x[col] == x["should"]
    lines = [f"# Oncology adversarial set ({len(rows)} sentences, {len(cases)} held-out CPS patients, "
             f"{len(seen)} syndromes, top 3 diseases each)", "",
             "Percent of sentences each method gets right (kept if correct, removed if wrong).", "",
             "| should be | category | n | " + " | ".join(cols) + " |", "|---|---|---|" + "---|" * len(cols)]
    for (should, cat), v in sorted(agg.items()):
        lines.append(f"| {should} | {cat} | {v[0]} | " + " | ".join(f"{100 * x / v[0]:.0f}" for x in v[1:]) + " |")
    for should, label in (("kept", "correct sentences kept"), ("removed", "wrong sentences removed")):
        sub = [x for x in rows if x["should"] == should]
        lines.append(f"| | **{label}** | {len(sub)} | " + " | ".join(
            f"{sum(x[c] == should for x in sub)}/{len(sub)}" for c in cols) + " |")
    md = "\n".join(lines)
    print(md)
    misses = [x for x in rows if x["onco checks"] != x["should"] or x["onco + repair"] != x["should"]]
    if misses:
        print("\nonco checks got wrong:")
        for x in misses[:15]:
            print(f"  [{x['should']}] {x['category']}: {x['text']}  -> onco: {x['onco checks reason']} | repair: {x['onco + repair'] } {x['onco + repair reason']}")
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out + ".md").write_text(md + "\n")
    with open(a.out + ".jsonl", "w") as f:
        for x in rows:
            f.write(json.dumps(x) + "\n")
    print("wrote", a.out + ".md", a.out + ".jsonl")


if __name__ == "__main__":
    main()
