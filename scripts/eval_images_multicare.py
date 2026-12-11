"""Image context on cancer case reports: MultiCaRe figures of patients with a cancer predisposition syndrome.

Data: MultiCaRe (Nievas Offidani and Delrieux, Data in Brief 2024; Zenodo 10.5281/zenodo.10079370, CC BY-NC-SA) has
open-access case reports with their figures, each figure labelled by kind (radiology, pathology, medical photograph,
endoscopy, ophthalmic imaging) and captioned by the authors. data/cancer_sets/multicare_selected.jsonl holds the
MultiCaRe cases whose title names one syndrome, with its OMIM diagnoses. Here: the dev half of those (onco.notes split
by paper; the test half stays locked) whose diagnosis is a cancer predisposition syndrome.

For every case and kind of image (up to MAX_IMAGES figures of that kind, described together as in the app):
1. Kind check: is the figure accepted by the section MultiCaRe's label puts it in? (a refusal here is a false one)
2. Findings against the caption: the caption is read by the note reader (rules), keeping the findings that kind of
   image can show (onco.images.fits_image). That is the reference. The image pipeline's present findings are compared
   with it (a finding matches when it is the reference term, an ancestor or a descendant): precision and recall, for
   one description and for the consensus of IMAGE_SAMPLES (default 3, kept when IMAGE_AGREE = 2 agree). Precision is
   the measured reliability of that section on cancer figures (the app uses an unmeasured 0.2 outside scans).
3. Ranking: the true syndrome's rank from the case text alone (syndrome names masked, as in onco.notes) and from the
   text plus the image findings (consensus, counted at the section's reliability, as in the app).
The model sees only the image (no caption, no note), so the caption is an independent reference.

    python scripts/eval_images_multicare.py download          # login node (internet): captions, labels, figures
    python scripts/eval_images_multicare.py run --limit 150   # with VISION_MODEL / VISION_ENDPOINT (sbatch file)
"""
from __future__ import annotations

import argparse
import copy
import csv
import json
import math
import random
import sys
import time
import urllib.request
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ZENODO = "https://zenodo.org/records/20416562/files/"
DATA = Path("data/multicare")
OUT_DEV = Path("results/images_multicare")


def out_dir(half: str) -> Path:
    """The dev half keeps its folder; any other half writes beside it, so a test run never overwrites dev."""
    return OUT_DEV if half == "dev" else Path(f"results/images_multicare_{half}")
MAX_IMAGES = 4
# MultiCaRe image_type -> section of the app (onco.images.SECTIONS); charts and ECG/EEG tracings are not images the
# app takes
SECTION_OF = {"radiology": "scan", "pathology": "pathology", "medical photograph": "skin", "endoscopy": "endoscopy",
              "ophthalmic imaging": "eye"}


def section_of(row):
    """The app section for a MultiCaRe image_type, whatever its spelling ("medical_photograph", "Medical photograph");
    None for charts and tracings."""
    kind = " ".join(str(row.get("image_type") or "").lower().replace("_", " ").replace("-", " ").split())
    if kind in SECTION_OF:
        return SECTION_OF[kind]
    return next((v for k, v in (("photo", "skin"), ("ophthalm", "eye"), ("endoscop", "endoscopy"),
                                ("patholog", "pathology"), ("radiolog", "scan")) if k in kind), None)
csv.field_size_limit(10 ** 9)


def selected(half="dev"):
    """MultiCaRe records of the half whose diagnosis is a cancer predisposition syndrome: [(record, cps truth)]."""
    from onco.notes import records
    rows = [x for x in records("data/cancer_sets", half) if x["source"] == "multicare"]
    return rows


def cmd_download(a):
    DATA.mkdir(parents=True, exist_ok=True)
    cap = DATA / "captions_and_labels.csv"
    if not cap.exists():
        print("[download] captions_and_labels.csv", flush=True)
        urllib.request.urlretrieve(ZENODO + "captions_and_labels.csv?download=1", cap)
    want = {x["id"].split(":", 1)[1] for x in selected(a.half)}
    files, kinds = defaultdict(set), defaultdict(int)
    with cap.open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if row["patient_id"] in want and section_of(row):
                files[row["patient_id"][:4]].add(row["file"])
                kinds[row["image_type"]] += 1
    print("[download] image types:", dict(kinds), flush=True)
    img = DATA / "images"
    img.mkdir(exist_ok=True)
    have = {p.name for p in img.iterdir()}
    files = {k: v - have for k, v in files.items() if v - have}
    print(f"[download] {sum(map(len, files.values()))} figures of {len(want)} cases, in {len(files)} archives", flush=True)
    for part, names in sorted(files.items()):
        z = DATA / f"{part}.zip"
        if not z.exists():
            print(f"[download] {part}.zip", flush=True)
            urllib.request.urlretrieve(ZENODO + f"{part}.zip?download=1", z)
        n = 0
        with zipfile.ZipFile(z) as zf:
            for info in zf.infolist():
                base = Path(info.filename).name
                if base in names and not (img / base).exists():
                    (img / base).write_bytes(zf.read(info))
                    n += 1
        print(f"[download] {part}: {n} figures extracted", flush=True)
        if not a.keep_zips:
            z.unlink()


def matches(ont, t, ref) -> bool:
    if t in ref:
        return True
    up = ont.ancestors(t)
    return any(r in up or t in ont.ancestors(r) for r in ref)


def cmd_run(a):
    import numpy as np
    from onco.reader import _hoofbeats
    _hoofbeats()
    from hoofbeats import cancer_sets as cs
    from onco.engine import Engine
    from onco import images as im
    from onco.notes import note_case
    from onco.reader import extractor

    e = Engine(log=lambda *x: None)
    ont, obo = e.ont, "data/kb/hp.obo"
    ext = extractor(obo)
    read = lambda text: ext.findings(text, source="image")
    llm = im.vision_model()
    if llm is None:
        raise SystemExit("set VISION_MODEL and VISION_ENDPOINT (a model on this computer)")
    rows = {}
    with (DATA / "captions_and_labels.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if section_of(row) and (DATA / "images" / row["file"]).exists():
                rows.setdefault(row["patient_id"], []).append(row)
    truth = cs.alias_truth(e.r)
    recs = [x for x in selected(a.half) if any(t in e.cps.diseases for t in x["truth"])
            and x["id"].split(":", 1)[1] in rows and not (x["label"] and cs.label(x, truth) != x["label"])]
    random.Random("images_multicare").shuffle(recs)
    recs = recs[:a.limit]
    print(f"[run] {len(recs)} cases with figures, model {llm.model}", flush=True)

    # cases, text-only rankings and the checklists (sequential: the engine is not shared across threads)
    jobs = []
    for x in recs:
        c = note_case(e, x, cs, obo)
        s0 = e.combined(c, c.leak, genes=False)
        leading = [m for g in e.cps.grouped(e.ids(s0))[:4] for m in g["members"][:3]]
        known = list(c.present) + list(c.absent)
        by_sec = defaultdict(list)
        for row in rows[x["id"].split(":", 1)[1]]:
            by_sec[section_of(row)].append(row)
        for sec, figs in sorted(by_sec.items()):
            figs = figs[:MAX_IMAGES]
            region = next((f.get("radiology_region_granular") or f.get("radiology_region") or "" for f in figs
                           if sec == "scan"), "")
            region = region if region.lower() not in ("", "none", "nan") else ""
            jobs.append({"rec": x, "case": c, "s0": s0, "section": sec, "figs": figs, "region": region,
                         "items": im.checklist(e.r, sec, leading, known, c.leak, region=region)})
    print(f"[run] {len(jobs)} image groups; describing", flush=True)

    def describe(j):
        imgs = [{"path": str(DATA / "images" / f["file"]), "when": "current",
                 "modality": f.get("image_subtype") or im.SECTIONS[j["section"]]["modalities"][0],
                 "location": j["region"]} for f in j["figs"]]
        return im.describe(llm, j["section"], imgs, j["case"].meta.get("age"), j["case"].meta.get("sex") or "",
                           "", j["items"])
    t0 = time.time()
    with ThreadPoolExecutor(a.workers) as pool:
        results = list(pool.map(describe, jobs))
    print(f"[run] described in {time.time() - t0:.0f} s", flush=True)

    out_groups, by_case = [], defaultdict(list)
    for j, res in zip(jobs, results):
        ref = {ont.resolve(f.hpo_id) for fig in j["figs"] for f in read(fig["caption"])
               if getattr(f.status, "value", f.status) == "present"}
        ref = {t for t in ref if t and im.fits_image(ont, j["section"], t)}
        row = {"case": j["rec"]["id"], "label": j["rec"]["label"], "section": j["section"], "n_images": len(j["figs"]),
               "region": j["region"], "accepted": not res.error.startswith("the images look like"),
               "error": res.error, "ref": len(ref)}
        if not res.error:
            single = copy.copy(res)
            single.samples = []
            p1, _, _ = im.findings(single, read, ont, j["region"])
            pc, ac, _ = im.findings(res, read, ont, j["region"])
            for tag, got in (("single", p1), ("consensus", pc)):
                row[f"{tag}_found"] = len(got)
                row[f"{tag}_right"] = sum(matches(ont, t, ref) for t in got)
                row[f"{tag}_recalled"] = sum(any(matches(ont, t, {r}) for t in got) for r in ref)
            row["agree"] = f"{res.agree[0]}/{res.agree[1]}"
            by_case[j["rec"]["id"]].append((j["section"], pc, ac))
        out_groups.append(row)

    # ranking: text alone vs text + image findings (consensus), as the app adds them
    out_cases = []
    for j in {jj["rec"]["id"]: jj for jj in jobs}.values():
        c, truth = j["case"], j["rec"]["truth"]
        g = np.array([d in truth for d in e.rc.diseases])
        rank = lambda s: int((s[~g] >= s[g].max()).sum()) + 1
        r0 = rank(j["s0"])
        add_p, add_a, rel = list(c.present), list(c.absent), {}
        for sec, pc, ac in by_case.get(j["rec"]["id"], []):
            for t in pc:
                if t not in add_a and t not in add_p:
                    add_p.append(t)
                    rel[t] = max(rel.get(t, 0), im.RELIABILITY[sec])
            for t in ac:
                if t not in add_p and t not in add_a:
                    add_a.append(t)
                    rel[t] = max(rel.get(t, 0), im.RELIABILITY[sec])
        c2 = copy.copy(c)
        c2.present, c2.absent = add_p, add_a
        c2.meta = {**c.meta, "reliability": rel}
        r1 = rank(e.combined(c2, c.leak, genes=False))
        out_cases.append({"case": j["rec"]["id"], "label": j["rec"]["label"], "rank_text": r0, "rank_text_images": r1,
                          "image_findings": len(rel)})

    OUT = out_dir(a.half)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in (("groups.csv", out_groups), ("cases.csv", out_cases)):
        with (OUT / name).open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=sorted({k for r in data for k in r}))
            w.writeheader()
            w.writerows(data)
    (OUT / "report.md").write_text(report(out_groups, out_cases, llm.model, a.half), encoding="utf-8")
    print((OUT / "report.md").read_text(encoding="utf-8"))


def report(groups, cases, model, half) -> str:
    from onco import images as im
    pct = lambda x, n: f"{100 * x / n:.1f}%" if n else "–"
    L = [f"# Image context on cancer case reports (MultiCaRe, {half} half, {time.strftime('%Y-%m-%d')})", "",
         f"Model {model}; {im.SAMPLES} descriptions per group, kept when {im.AGREE} agree; kind check "
         f"{'on' if im.CHECK_KIND else 'off'}. {len(cases)} cases with a cancer predisposition syndrome, "
         f"{len(groups)} image groups (one per case and kind of image, up to {MAX_IMAGES} figures). Reference: the "
         "authors' captions read by the note reader; the model saw only the images.", "",
         "## Kind check and findings against the captions", "",
         "| section | groups | accepted by kind check | described | caption findings | single: precision | "
         "single: recall | consensus: precision | consensus: recall |", "|" + "---|" * 9]
    for sec in [s for s in im.SECTIONS if any(g["section"] == s for g in groups)] + ["all"]:
        gs = [g for g in groups if sec == "all" or g["section"] == sec]
        d = [g for g in gs if not g["error"]]
        s = lambda k: sum(g.get(k, 0) for g in d)
        L.append(f"| {sec} | {len(gs)} | {pct(sum(g['accepted'] for g in gs), len(gs))} | {len(d)} | {s('ref')} | "
                 f"{pct(s('single_right'), s('single_found'))} ({s('single_found')}) | "
                 f"{pct(s('single_recalled'), s('ref'))} | {pct(s('consensus_right'), s('consensus_found'))} "
                 f"({s('consensus_found')}) | {pct(s('consensus_recalled'), s('ref'))} |")
    L += ["", "Precision: share of the image findings that the caption also reports (the term, a broader or a narrower "
          "one); in brackets, how many findings. Recall: share of the caption's findings the images gave. Captions "
          "are short and name what the authors wanted to show, so precision here is a lower bound.", "",
          "## Rank of the true syndrome", "",
          "| | cases | top 1 | top 3 | top 10 | median rank |", "|---|---|---|---|---|---|"]
    import statistics
    for k, name in (("rank_text", "case text"), ("rank_text_images", "case text + image findings")):
        v = [c[k] for c in cases]
        L.append(f"| {name} | {len(v)} | {pct(sum(x <= 1 for x in v), len(v))} | {pct(sum(x <= 3 for x in v), len(v))} "
                 f"| {pct(sum(x <= 10 for x in v), len(v))} | {statistics.median(v) if v else '–'} |")
    up = sum(c["rank_text_images"] < c["rank_text"] for c in cases)
    down = sum(c["rank_text_images"] > c["rank_text"] for c in cases)
    L += ["", f"Images moved the true syndrome up in {up} cases and down in {down} "
          f"({sum(c['image_findings'] > 0 for c in cases)} cases got at least one image finding). Syndrome names "
          "are masked in the case text; the case's own paper is removed from the knowledge base."]
    return "\n".join(L) + "\n"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("download")
    d.add_argument("--half", default="dev")
    d.add_argument("--keep-zips", action="store_true")
    r = sub.add_parser("run")
    r.add_argument("--half", default="dev")
    r.add_argument("--limit", type=int, default=150)
    r.add_argument("--workers", type=int, default=8)
    a = p.parse_args()
    {"download": cmd_download, "run": cmd_run}[a.cmd](a)


if __name__ == "__main__":
    main()
