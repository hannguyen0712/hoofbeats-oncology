"""Published examples as FHIR R4 records, read back with the SMART on FHIR client in hoofbeats.fhir."""
from __future__ import annotations

import base64
import json
import os
import re
import urllib.parse
from datetime import date
from pathlib import Path

HPO = "http://purl.obolibrary.org/obo/hp"
TAG = {"system": "urn:hoofbeats", "code": "published-example"}
EXAMPLE_ID = "urn:hoofbeats:example"
BUNDLED = "https://demo-ehr.hoofbeats.invalid/fhir"     # never resolves (.invalid is reserved); shown as "the demo EHR"
NOTE_CATEGORY = {"coding": [{"system": "http://hl7.org/fhir/us/core/CodeSystem/us-core-documentreference-category",
                             "code": "clinical-note", "display": "Clinical Note"}]}
NOTE_TYPE = {"coding": [{"system": "http://loinc.org", "code": "34117-2", "display": "History and physical note"}],
             "text": "Case report"}
PROBLEM = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-category",
                       "code": "problem-list-item", "display": "Problem List Item"}]}
ACTIVE = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-clinical", "code": "active"}]}
CONFIRMED = {"coding": [{"system": "http://terminology.hl7.org/CodeSystem/condition-ver-status", "code": "confirmed"}]}
SEX = {"FEMALE": "female", "MALE": "male", "OTHER_SEX": "other"}


def phenopacket_subject(store: Path, pp_id: str) -> dict:
    """Sex and age at last encounter from the example's phenopacket, when the store has it."""
    hit = next(iter(sorted(Path(store).rglob(f"{pp_id}.json"))), None)
    if not hit:
        return {}
    s = json.loads(hit.read_text()).get("subject", {})
    m = re.match(r"P(\d+)Y", ((s.get("timeAtLastEncounter") or {}).get("age") or {}).get("iso8601duration", ""))
    return {"sex": SEX.get(s.get("sex", "")), "age": int(m.group(1)) if m else None}


ROOT = Path(__file__).resolve().parents[1]


def example_age(example: str) -> int | None:
    """A published example's age at report. The FHIR birthDate is only that age counted back from the day the record
    was written, so read the age from the example (or its phenopacket) instead: it must not grow by a year each
    January."""
    path = ROOT / example
    if not example or not path.is_file():
        return None
    ex = json.loads(path.read_text())
    if ex.get("age") is not None:
        return int(ex["age"])
    src = ex.get("source") or {}
    if isinstance(src, str):
        try:
            import ast
            src = ast.literal_eval(src)
        except (ValueError, SyntaxError):
            src = {}
    store = Path(os.environ.get("ONCO_DATA", ROOT / "data")) / "phenopacket-store"
    return phenopacket_subject(store, src["phenopacket"]).get("age") if src.get("phenopacket") and store.exists() else None


def patient_id(example) -> str:
    return "hb-" + re.sub(r"[^a-z0-9]+", "-", Path(example).stem.lower())


def to_bundle(example: Path, names: dict, store: Path | None = None, today: date | None = None) -> dict:
    """A transaction bundle (PUT, so loading twice changes nothing) for one published example."""
    ex = json.loads(Path(example).read_text())
    src = ex.get("source") or {}
    sub = phenopacket_subject(store, src["phenopacket"]) if store and src.get("phenopacket") else {}
    age, sex = ex.get("age") or sub.get("age"), ex.get("sex") or sub.get("sex")
    pid = patient_id(example)
    pmid = src.get("pmid") or next((p.split(":")[1] for p in ex.get("source_pmids", [])), "")
    cite = src.get("citation") or f"PMID {pmid}"
    meta = {"tag": [TAG]}
    patient = {"resourceType": "Patient", "id": pid, "meta": meta, "active": True,
               "identifier": [{"system": EXAMPLE_ID, "value": f"examples/published/{Path(example).name}"},
                              {"system": "https://pubmed.ncbi.nlm.nih.gov", "value": pmid}],
               "name": [{"text": f"Published patient (PMID {pmid})"}]}
    if sex:
        patient["gender"] = sex
    if age is not None:
        y = (today or date.today()).year
        patient["birthDate"] = f"{y - int(age)}-01-01"      # age at report; the day is not published
    out = [patient]
    ref = {"reference": f"Patient/{pid}"}
    if ex.get("note_text"):
        out.append({"resourceType": "DocumentReference", "id": f"{pid}-note", "meta": meta, "status": "current",
                    "type": NOTE_TYPE, "category": [NOTE_CATEGORY], "subject": ref,
                    "description": f"Case text from {cite} ({src.get('licence', 'see source')}); syndrome names and "
                                   "gene symbols masked.",
                    "content": [{"attachment": {"contentType": "text/plain; charset=utf-8",
                                                "data": base64.b64encode(ex["note_text"].encode()).decode()}}]})
    for i, t in enumerate(x for x in ex.get("hpo_terms", []) if x.get("status", "present") == "present"):
        label = names.get(t["id"], t["id"])
        out.append({"resourceType": "Condition", "id": f"{pid}-c{i}", "meta": meta, "subject": ref,
                    "category": [PROBLEM], "clinicalStatus": ACTIVE, "verificationStatus": CONFIRMED,
                    "code": {"coding": [{"system": HPO, "code": t["id"], "display": label}], "text": label}})
    for i, x in enumerate(ex.get("images") or []):
        f = Path(example).parent / x["path"]
        if f.exists():
            ctype = "image/png" if f.suffix.lower() == ".png" else "image/jpeg"
            out.append({"resourceType": "Media", "id": f"{pid}-m{i}", "meta": meta, "status": "completed",
                        "subject": ref, "modality": {"text": x.get("modality") or "Other"},
                        "content": {"contentType": ctype, "title": x.get("id") or f.name,
                                    "url": f.relative_to(Path(example).parents[2]).as_posix(),
                                    "data": base64.b64encode(f.read_bytes()).decode()}})
    for i, r in enumerate(ex.get("family_history") or []):
        cond = {"code": {"text": r["cancer"]}}
        if isinstance(r.get("age"), (int, float)):
            cond["onsetAge"] = {"value": r["age"], "unit": "years", "system": "http://unitsofmeasure.org", "code": "a"}
        out.append({"resourceType": "FamilyMemberHistory", "id": f"{pid}-f{i}", "meta": meta, "status": "completed",
                    "patient": ref, "relationship": {"text": r.get("relative") or "relative"}, "condition": [cond]})
    return {"resourceType": "Bundle", "type": "transaction",
            "entry": [{"fullUrl": f"{r['resourceType']}/{r['id']}", "resource": r,
                       "request": {"method": "PUT", "url": f"{r['resourceType']}/{r['id']}"}} for r in out]}


class BundleServer:
    """Answers the FHIR reads hoofbeats.fhir.FhirClient makes, from bundle files: the same client code runs where no
    FHIR server can be reached (the public demo). Supports read by id and search by patient and category."""

    def __init__(self, folder: Path, base: str = BUNDLED):
        self.base, self.res = base.rstrip("/"), {}
        for f in sorted(Path(folder).glob("*.json")):
            for e in json.loads(f.read_text()).get("entry", []):
                r = e["resource"]
                self.res[(r["resourceType"], r["id"])] = r

    def __call__(self, method, url, headers=None, data=None, timeout=30):
        u = urllib.parse.urlparse(url)
        path = u.path[len(urllib.parse.urlparse(self.base).path):].strip("/").split("/")
        q = dict(urllib.parse.parse_qsl(u.query))
        if method != "GET" or not url.startswith(self.base):
            return 404, {}, b'{"resourceType": "OperationOutcome"}'
        if len(path) == 2:
            r = self.res.get((path[0], path[1]))
            return (200, {}, json.dumps(r).encode()) if r else (404, {}, b'{"resourceType": "OperationOutcome"}')
        rtype, pid, cat = path[0], q.get("patient", "").split("/")[-1], q.get("category")

        def keep(r):
            who = (r.get("subject") or r.get("patient") or {}).get("reference", "").split("/")[-1]
            cats = {c.get("code") for cc in r.get("category", []) for c in cc.get("coding", [])}
            return (not pid or who == pid or (rtype == "Patient" and r["id"] == pid)) and (not cat or cat in cats)
        hits = [r for (t, _), r in self.res.items() if t == rtype and keep(r)]
        return 200, {}, json.dumps({"resourceType": "Bundle", "type": "searchset", "total": len(hits),
                                    "entry": [{"resource": r} for r in hits]}).encode()


def patients(base: str, get) -> list[dict]:
    """The published-example patients on this server: id, label, age, sex."""
    from hoofbeats.fhir import FhirClient, age_years
    found = FhirClient(base, "", get).search("Patient", _tag=f"{TAG['system']}|{TAG['code']}", _count=50)
    ex = lambda p: next((i["value"] for i in p.get("identifier", []) if i.get("system") == EXAMPLE_ID), "")
    out = []
    for p in found:
        age = example_age(ex(p)) if ex(p) else None
        out.append({"id": p["id"], "label": (p.get("name") or [{}])[0].get("text") or p["id"],
                    "age": age if age is not None else age_years(p.get("birthDate")), "sex": p.get("gender")})
    return out


def import_case(base: str, pid: str, get, token: str = "") -> tuple[dict, dict, list[str]]:
    """Read one patient over FHIR into a case (hoofbeats.fhir.to_case), the example it came from, and what was read."""
    from hoofbeats.fhir import FhirClient, to_case
    rec = FhirClient(base, token, get).patient_record(pid)
    # problems coded in HPO become findings directly; the rest go into the note's problem list for the note reader
    is_hpo = lambda x: any(c.get("system") == HPO for c in (x.get("code") or {}).get("coding", []))
    hpo = [c for x in rec["Condition"] if is_hpo(x) for c in x["code"]["coding"] if c.get("system") == HPO]
    case = to_case(dict(rec, Condition=[x for x in rec["Condition"] if not is_hpo(x)]), base)
    if hpo:
        case["hpo_terms"] = [{"id": c["code"], "status": "present"} for c in hpo]
    example = next((i["value"] for i in rec["Patient"].get("identifier", []) if i.get("system") == EXAMPLE_ID), "")
    fixed = example_age(example) if example else None
    if fixed is not None:               # a published patient keeps the age of the report, whatever today's date
        case["age"] = fixed
    try:
        media = FhirClient(base, token, get).search("Media", patient=pid)
    except Exception as e:                  # images are optional: the record is read without them
        media, rec["errors"] = [], rec["errors"] + [f"Media: {e}"[:200]]
    case["media"] = [{"title": (m.get("content") or {}).get("title", ""), "modality": (m.get("modality") or {}).get("text", ""),
                      "url": (m.get("content") or {}).get("url", ""), "data": (m.get("content") or {}).get("data", ""),
                      "contentType": (m.get("content") or {}).get("contentType", "")} for m in media]
    read = {"notes": len(rec["notes"]), "problems": len(rec["Condition"]),
            "family history": len(rec["FamilyMemberHistory"]), "observations": len(rec["Observation"]),
            "images": len(media)}
    return case, {"example": example, "read": read, "server": base}, rec["errors"]
