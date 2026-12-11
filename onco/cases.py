from __future__ import annotations

import json
import re
import urllib.request
import zipfile
from pathlib import Path

from .family import relatives
from .markers import read as tumour_markers
from .ranker import Case

HPO_RELEASE, STORE_RELEASE = "v2026-09-01", "0.1.27"
HPO_FILES = ("hp.obo", "phenotype.hpoa", "genes_to_disease.txt")


def download(dest="data", latest=False, missing_only=False, log=print):
    kb, pps = Path(dest, "kb"), Path(dest, "phenopacket-store")
    kb.mkdir(parents=True, exist_ok=True)
    pps.mkdir(parents=True, exist_ok=True)
    hpo = ("https://github.com/obophenotype/human-phenotype-ontology/releases/"
           + ("latest/download/" if latest else f"download/{HPO_RELEASE}/"))
    store = ("https://github.com/monarch-initiative/phenopacket-store/releases/"
             + ("latest/download/" if latest else f"download/{STORE_RELEASE}/") + "all_phenopackets.zip")
    # each file is written under a temporary name and renamed when complete, so an interrupted start (a host restart
    # mid-download) leaves nothing that a later missing_only start would take for a finished file
    for f in HPO_FILES:
        if not (missing_only and (kb / f).exists()):
            log("downloading", f)
            urllib.request.urlretrieve(hpo + f, kb / (f + ".part"))
            (kb / (f + ".part")).replace(kb / f)
    done = pps / ".complete"
    if missing_only and (done.exists() or any(pps.rglob("*.json")) and not (pps / "all.zip.part").exists()):
        return
    log("downloading Phenopacket Store")
    urllib.request.urlretrieve(store, pps / "all.zip.part")
    with zipfile.ZipFile(pps / "all.zip.part") as z:
        z.extractall(pps)
    (pps / "all.zip.part").replace(pps / "all.zip")
    done.touch()


def from_phenopacket(obj: dict, path="") -> Case | None:
    if not isinstance(obj, dict) or "interpretations" not in obj:
        return None
    feats = [(pf["type"]["id"], bool(pf.get("excluded"))) for pf in obj.get("phenotypicFeatures", [])
             if pf.get("type", {}).get("id")]
    truth, genes = [], []
    for it in obj["interpretations"]:
        diag = it.get("diagnosis", {})
        truth.append(diag.get("disease", {}).get("id"))
        for gi in diag.get("genomicInterpretations", []):
            genes.append(gi.get("variantInterpretation", {}).get("variationDescriptor", {})
                         .get("geneContext", {}).get("symbol"))
    pmids = [r["id"] for r in obj.get("metaData", {}).get("externalReferences", []) if r.get("id", "").startswith("PMID:")]
    pmids += [f"PMID:{m}" for m in re.findall(r"PMID_(\d+)", obj.get("id", ""))]
    sex = (obj.get("subject") or {}).get("sex")
    return Case(obj.get("id", Path(path).stem), [t for t, x in feats if not x], [t for t, x in feats if x],
                [t for t in dict.fromkeys(truth) if t], [g for g in dict.fromkeys(genes) if g], list(dict.fromkeys(pmids)),
                {"path": str(path), **({"sex": sex.lower()} if sex in ("MALE", "FEMALE") else {})})


def load_phenopackets(root) -> list[Case]:
    root, out = Path(root), []
    for p in [root] if root.is_file() else sorted(root.rglob("*.json")):
        try:
            c = from_phenopacket(json.loads(p.read_text(encoding="utf-8")), p)
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if c:
            out.append(c)
    return out


def from_profile(obj: dict, ont, path="") -> Case:
    def terms(xs):
        got, bad = [], []
        for x in xs:
            (got if (t := ont.lookup(x)) else bad).append(t or x)
        if bad:
            raise SystemExit(f"{path}: not HPO terms or exact HPO names: {', '.join(bad)}")
        return got
    meta = {k: obj[k] for k in ("age", "sex", "family_history", "notes") if obj.get(k)}
    meta["relatives"], meta["markers"] = relatives(obj.get("family_history"), ont), tumour_markers(obj.get("notes") or "")
    meta["text"] = obj.get("notes") or ""
    return Case(obj.get("id", Path(path).stem), terms(obj.get("present", [])), terms(obj.get("absent", [])),
                obj.get("truth", []), obj.get("genes", []), obj.get("papers", []), {"path": str(path), **meta})


def from_example(obj: dict, ont, path="") -> Case | None:
    """The app's published examples (examples/published/*.json): HPO terms with a status, the case's note, its
    diagnosis and its papers (so the case's own paper is removed before scoring). Fields may be lists or their text."""
    if "hpo_terms" not in obj and "note_text" not in obj:
        return None
    import ast
    lit = lambda v: ast.literal_eval(v) if isinstance(v, str) and v[:1] in "[{" else v
    terms = lit(obj.get("hpo_terms")) or []
    ids = lambda st: list(dict.fromkeys(i for t in terms if t.get("status", "present") == st
                                        and (i := ont.lookup(str(t.get("id") or "")))))
    note = obj.get("note_text") or ""
    meta = {k: obj[k] for k in ("age", "sex") if obj.get(k)}
    meta.update(notes=note, text=note, family_history=obj.get("family_history") or None,
                relatives=relatives(obj.get("family_history"), ont), markers=tumour_markers(note))
    meta = {k: v for k, v in meta.items() if v not in (None, "")} | {"relatives": meta["relatives"], "markers": meta["markers"]}
    return Case(obj.get("case_id") or Path(path).stem, ids("present"), ids("absent"), list(lit(obj.get("truth")) or []),
                list(obj.get("genes") or []), list(lit(obj.get("source_pmids")) or []), {"path": str(path), **meta})


def read_case(path, ont) -> Case:
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    return from_phenopacket(obj, path) or from_example(obj, ont, path) or from_profile(obj, ont, path)
