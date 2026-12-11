# Next tests for the oncology demo: the parent repo's test suggestions (hoofbeats.workup: MAxO, LOINC2HPO and the
# oncology test list, with effort tiers), run on this engine's ranking and calibrated probabilities.
import re
from functools import lru_cache
from types import SimpleNamespace

import numpy as np

REFERRAL = re.compile(r"\b(evaluation|assessment|consultation|referral|counsel+ing)\b", re.I)


def _workup(kb="data/kb"):
    # the parent repo's ranker (for its test catalog and disease profiles) and workupper; None if not available.
    # One cache entry per folder: _workup() and _workup("data/kb") used to be two keys of a one-entry cache, so each
    # analysis in the app loaded the knowledge base twice (about 20 s)
    return _load_workup(str(kb))


@lru_cache(maxsize=4)
def _load_workup(kb):
    try:
        from .reader import _hoofbeats
        _hoofbeats()
        from hoofbeats.__main__ import load_kb
        from hoofbeats.workup import load_workupper
    except (SystemExit, ImportError):
        return None
    hr = load_kb(SimpleNamespace(kb=kb, common="none", prior_weight=1.0, absent_weight=0.5, absent_min_freq=0.8,
                                 common_hpo=None, use_onset=False, use_sex=False))
    wk = load_workupper(hr, kb, use_gtr=False)
    return (hr, wk) if wk else None


MEASURE = re.compile(r"\b(concentration|level|count|ratio|proportion|activity|measurement|test|imaging|scan|"
                     r"ultrasonography|biopsy|panel|assay|examination|CT|MRI|graphy|scopy)\b", re.I)


def label(name: str) -> str:
    # LOINC2HPO groups are named after the abnormal result they detect ("Azotemia", "bleeding"); say they are tests
    loinc = "(LOINC test)" in (name or "")
    name = re.sub(r"\s*\((LOINC|MAxO) test\)$", "", name or "").strip()
    if loinc and not MEASURE.search(name) and not name.lower().startswith("lab test"):
        name = "lab test for " + (name if name[:2].isupper() else name[:1].lower() + name[1:])
    return name


def dedupe(xs: list[dict]) -> list[dict]:
    # one test per result pattern ("hormone measurement" and "circulating hormone measurement" look for the same)
    seen, out = set(), []
    for x in xs:
        key = (tuple(sorted(x.get("p_pos", {}).items())), tuple(t["id"] for t in x["terms"])) if x.get("p_pos") else \
              tuple(t["id"] for t in x["terms"])
        if key not in seen:
            seen.add(key)
            out.append(dict(x, test=label(x["test"])))
    return out


def useful(name: str) -> bool:
    from hoofbeats.workup import is_generic
    return not is_generic(name) and not REFERRAL.search(name or "")


def next_tests(c, rc_diseases, cal, shown, exclude=frozenset(), kb="data/kb", n=3) -> dict:
    # cal: this engine's calibrated probabilities over rc_diseases; shown: the diseases in display order.
    # Returns {"separate": tests that tell the top 3 apart, "diseases": {id: tests to confirm or rule it out}}.
    got = _workup(kb)
    if got is None:
        return {"separate": [], "diseases": {}}
    hr, wk = got
    from hoofbeats.model import Case as HCase, Finding, Ranking, Status
    from hoofbeats.workup import DIFFERENTIAL, known_sets, ranker_probs, workup_json
    hc = HCase(c.case_id, [Finding(t, Status.PRESENT, "note") for t in c.present]
               + [Finding(t, Status.ABSENT, "note") for t in c.absent],
               meta={"sex": c.meta.get("sex"), "history": str(c.meta.get("notes") or "")})
    # this engine's probabilities on the parent's disease list: with T = 1 and the top's share set to theirs,
    # ranker_probs gives back exactly these probabilities, so the post-test numbers match the ones on screen
    p = dict(zip(rc_diseases, cal))
    ls = np.log(np.array([max(p.get(d, 0.0), 1e-12) for d in hr.diseases]))
    order = np.lexsort((np.arange(len(ls)), -ls))
    inside = float(np.exp(ls[order[:DIFFERENTIAL]]).sum())
    ranking = Ranking(hr.diseases, ls, np.exp(ls), order)
    shown = [d for d in shown if d in hr.d_index]
    w = wk.build(hc, ranking, exclude, len(shown), n + 3, calib=(1.0, inside), shown=shown)
    j = workup_json(w, n + 3)
    yes, no = known_sets(hr.ont, hc)
    sex = c.meta.get("sex")
    feats = {d: wk.features(d, exclude, yes, no, sex) for d in shown[:3]}

    def terms(tid):
        # the findings a test looks for in the leading diseases, most common first (what a result tells us)
        best = {}
        for fs in feats.values():
            for s in fs:
                if tid in wk.cat.observing(s.hpo_id):
                    best[s.hpo_id] = max(best.get(s.hpo_id, 0.0), getattr(s, "freq", 0.0) or 0.0)
        return [{"id": t, "name": hr.ont.name(t)} for t in sorted(best, key=lambda t: -best[t])]

    probs = ranker_probs(ranking, (1.0, inside))
    sep = [dict(x, terms=terms(x["id"])) for x in wk.separate(hc, shown[:3], probs, exclude, yes, no, sex, set(), n=40)
           if useful(x["test"])]
    # first the tests that could confirm one of the two leading diseases, then the ones that only rule out the third
    lead = set(shown[:2])
    sep.sort(key=lambda x: max((p for d, p in x["p_pos"].items() if d in lead), default=0) < 0.3)
    sep = dedupe(sep)[:n]
    dis = {}
    for d in j["diseases"]:
        tests = [x for x in d["tests"] + d["review"] if useful(x["test"]) and not x["done"]][:n + 2]
        dis[d["id"]] = dedupe([dict(x, terms=[{"id": s["hpo_id"], "name": s["name"]} for s in x["shows"]]) for x in tests])[:n]
    return {"separate": [{k: v for k, v in x.items() if k != "score"} for x in sep], "diseases": dis}

