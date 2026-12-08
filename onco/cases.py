from __future__ import annotations

import json
import re
import urllib.request
import zipfile
from pathlib import Path

from .family import relatives
from .markers import read as tumour_markers
from .ranker import Case

HPO_URL = "https://github.com/obophenotype/human-phenotype-ontology/releases/latest/download/"
PPS_URL = "https://github.com/monarch-initiative/phenopacket-store/releases/latest/download/all_phenopackets.zip"


def download(dest="data"):
    kb, pps = Path(dest, "kb"), Path(dest, "phenopacket-store")
    kb.mkdir(parents=True, exist_ok=True)
    pps.mkdir(parents=True, exist_ok=True)
    for f in ("hp.obo", "phenotype.hpoa", "genes_to_disease.txt"):
        print("downloading", f)
        urllib.request.urlretrieve(HPO_URL + f, kb / f)
    print("downloading Phenopacket Store")
    urllib.request.urlretrieve(PPS_URL, pps / "all.zip")
    with zipfile.ZipFile(pps / "all.zip") as z:
        z.extractall(pps)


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
    return Case(obj.get("id", Path(path).stem), terms(obj.get("present", [])), terms(obj.get("absent", [])),
                obj.get("truth", []), obj.get("genes", []), obj.get("papers", []), {"path": str(path), **meta})


def read_case(path, ont) -> Case:
    obj = json.loads(Path(path).read_text(encoding="utf-8"))
    return from_phenopacket(obj, path) or from_profile(obj, ont, path)
