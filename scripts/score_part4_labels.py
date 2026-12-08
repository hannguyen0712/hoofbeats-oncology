"""Score blind labels of model-written sentences against the Part 4 checks.

    python scripts/score_part4_labels.py results/llm_onco/fresh_X.jsonl labels_anushree.csv [labels_second.csv]

Label column: S = supported by the cited evidence, U = not supported (anything else is skipped).
Reports, with the first label file as the reference:
  shown unsupported   U among sentences the checks kept (the number a clinician would see), with a 95% upper bound
  caught              U among sentences the checks removed
  wrongly removed     S among sentences the checks removed
and, with a second file, agreement (Cohen's kappa) on the sentences both labelled.
"""
import csv
import json
import sys
from scipy.stats import beta


def labels(path):
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            v = (row.get("label (S/U)") or row.get("label") or "").strip().upper()[:1]
            if v in ("S", "U"):
                out[row["id"]] = v
    return out


def upper(k, n):      # one-sided 95% Clopper-Pearson upper bound
    return 1.0 if n == 0 else (1.0 if k == n else beta.ppf(0.95, k + 1, n - k))


def kappa(a, b):
    ids = sorted(set(a) & set(b))
    if not ids:
        return None, 0
    po = sum(a[i] == b[i] for i in ids) / len(ids)
    pa = sum(a[i] == "S" for i in ids) / len(ids)
    pb = sum(b[i] == "S" for i in ids) / len(ids)
    pe = pa * pb + (1 - pa) * (1 - pb)
    return (1.0 if pe == 1 else (po - pe) / (1 - pe)), len(ids)


def main():
    rows = {x["id"]: x for x in map(json.loads, open(sys.argv[1]))}
    lab = labels(sys.argv[2])
    done = [i for i in rows if i in lab]
    kept = [i for i in done if rows[i]["ok"]]
    rem = [i for i in done if not rows[i]["ok"]]
    ku = sum(lab[i] == "U" for i in kept)
    ru = sum(lab[i] == "U" for i in rem)
    print(f"labelled {len(done)} of {len(rows)} sentences")
    print(f"shown unsupported: {ku}/{len(kept)} ({ku / max(len(kept), 1):.1%}; 95% upper bound "
          f"{upper(ku, len(kept)):.1%})")
    print(f"caught (unsupported among removed): {ru}/{len(rem)}")
    print(f"wrongly removed (supported among removed): {len(rem) - ru}/{len(rem)}")
    allu = ku + ru
    print(f"unsupported sentences the model wrote: {allu}/{len(done)} ({allu / max(len(done), 1):.1%}); "
          f"checks removed {ru} of them")
    if len(sys.argv) > 3:
        k, n = kappa(lab, labels(sys.argv[3]))
        print(f"agreement on {n} sentences labelled by both: kappa {k:.2f}" if k is not None else "no overlap")
    for i in [i for i in kept if lab[i] == "U"][:10]:
        print(f"  shown but unsupported: {rows[i]['text']}")


if __name__ == "__main__":
    main()
