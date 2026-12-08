from __future__ import annotations

from .cases import from_profile


def phenotype_names(ont) -> list[str]:
    keep = ont.descendants("HP:0000118")
    return sorted({ont.name(t) for t in keep if t in ont.terms and not ont.terms[t].obsolete})


def family_rows(family_history) -> list[dict]:
    if isinstance(family_history, list):
        return [{"relative": x.get("relative", ""), "cancer": x.get("cancer", ""), "age": x.get("age")} for x in family_history]
    rows = []
    for part in str(family_history or "").split(";"):
        if ":" in part:
            who, cancer = (x.strip() for x in part.split(":", 1))
            rows.append({"relative": who, "cancer": cancer, "age": None})
    return rows


def profile(age, sex, present, absent, genes, family, notes, case_id="web-patient") -> dict:
    rows = [{"relative": str(r.get("relative") or "").strip(), "cancer": str(r.get("cancer") or "").strip(),
             "age": r.get("age") if r.get("age") == r.get("age") else None} for r in family or []]
    out = {"id": case_id, "age": str(age or "").strip(), "sex": sex if sex in ("female", "male") else "",
           "present": list(present), "absent": list(absent), "genes": list(genes),
           "family_history": [r for r in rows if r["cancer"]], "notes": (notes or "").strip()}
    return {k: v for k, v in out.items() if v not in ("", [], None) or k == "present"}


def case(obj: dict, ont):
    return from_profile(obj, ont, obj.get("id", "web-patient"))
