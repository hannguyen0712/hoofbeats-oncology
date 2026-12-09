# Profile-size shrinkage of the combined ranking, chosen on dev only: the Phenopacket Store dev diseases and the dev
# case-report notes. A disease annotated with one or two terms gets a high profile similarity whenever those terms
# match. The held-out rows are printed for information: that set has been seen, so they cannot choose k.
#   python scripts/profile_shrink.py [--data data/cancer_sets]
import argparse
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from onco.engine import BETA, LAMBDA, Engine   # noqa: E402
from onco.evaluate import pool, table          # noqa: E402
from onco import notes                         # noqa: E402

GRID = [0.0, 0.5, 1.0, 2.0, 4.0]


def parts(e, c):
    bare = replace(c, genes=[])
    ev = sum(e.weights[k] * v for k, v in e.evidence(c).items() if e.weights.get(k))
    return (e.rc.score(bare, c.leak).log_scores, e.profiles.scores(bare, c.leak), e.library.disease_scores(bare), ev,
            np.array([d in c.truth for d in e.rc.diseases]), c.truth)


def score(e, p, k):
    a, b, lib, ev, _, _ = p
    w = e.profile_size / (e.profile_size + k) if k else 1.0
    return a + BETA * b * w + LAMBDA * lib + ev


def rank(s, g):
    return int((s[~g] >= s[g].max()).sum()) + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/cancer_sets")
    ap.add_argument("--out", default="results")
    a = ap.parse_args()
    e = Engine(log=lambda *x: None)
    pp = {}
    for split, kind, c in pool(e):
        pp.setdefault((split, kind), []).append(parts(e, c))
    nn = [parts(e, c) for x, c in notes.cases(e, a.data, "dev", str(ROOT / "data/kb/hp.obo"), log=lambda *x: None) if x["label"]]
    pct = lambda v: f"{100 * np.mean(v):.1f}"
    rows, held = [], []
    for k in GRID:
        r = [k]
        for kind in ("cps", "cps + tumour", "other + tumour"):
            ranks = np.array([rank(score(e, p, k), p[4]) for p in pp[("dev", kind)]])
            r += [f"{pct(ranks <= 1)} / {pct(ranks <= 10)}"]
        fam = np.array([e.cps.family_rank(e.ids(score(e, p, k)), p[5]) or np.inf for p in nn])
        top = np.array([rank(score(e, p, k), p[4]) for p in nn])
        rows.append(r + [f"{pct(fam <= 1)} / {pct(fam <= 3)}", pct(top <= 10)])
        h = [k]
        for kind in ("cps", "cps + tumour", "other + tumour"):
            ranks = np.array([rank(score(e, p, k), p[4]) for p in pp[("held", kind)]])
            h += [f"{pct(ranks <= 1)} / {pct(ranks <= 10)}"]
        held.append(h)
    groups = ["CPS, Top-1 / Top-10", "CPS + tumour", "other + tumour"]
    md = "\n\n".join([
        "# Profile-size shrinkage of the combined ranking",
        "The profile score of a disease with n annotations is scaled by n / (n + k). k = 0 is the shipped ranking "
        f"(onco/engine.py PROFILE_SHRINK). Dev: {sum(len(v) for (s, _), v in pp.items() if s == 'dev')} Phenopacket "
        f"Store patients and {len(nn)} syndrome notes.",
        "## Dev (chooses k)",
        table(["k"] + [f"Phenopacket dev {g}" for g in groups] + ["dev notes: family Top-1 / Top-3", "dev notes: Top-10"], rows),
        "## Held-out Phenopacket Store (already seen; for information, not for choosing k)",
        table(["k"] + groups, held)])
    Path(a.out).mkdir(parents=True, exist_ok=True)
    Path(a.out, "profile_shrink.md").write_text(md + "\n")
    print(md)


if __name__ == "__main__":
    main()
