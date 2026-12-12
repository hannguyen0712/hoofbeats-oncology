from __future__ import annotations

import re

DOMINANT, RECESSIVE = "HP:0000006", "HP:0000007"
FAMILY_WEIGHT, FAMILY_LATE = 4.0, 1.0

MORPHOLOGY = [
    (r"adrenal cortical|adrenocortical", "HP:0006744"), (r"choroid plexus (carcinoma|tumou?r)", "HP:0030392"),
    (r"choroid plexus papilloma", "HP:0200022"), (r"osteosarcoma", "HP:0002669"), (r"rhabdomyosarcoma", "HP:0002859"),
    (r"leiomyosarcoma", "HP:0100243"), (r"liposarcoma", "HP:0012034"), (r"fibrosarcoma", "HP:0100244"),
    (r"ewing", "HP:0012254"), (r"chondrosarcoma", "HP:0006765"), (r"synovial sarcoma", "HP:0012570"),
    (r"angiosarcoma", "HP:0200058"), (r"peripheral nerve sheath|mpnst", "HP:0100697"), (r"sarcoma", "HP:0030448"),
    (r"glioblastoma", "HP:0012174"), (r"astrocytoma", "HP:0009592"), (r"medulloblastoma", "HP:0002885"),
    (r"ependymoma", "HP:0002888"), (r"oligodendroglioma", "HP:0033681"), (r"glioma", "HP:0009733"),
    (r"meningioma", "HP:0002858"), (r"lymphoblastic", "HP:0006721"), (r"chronic lymphocytic", "HP:0005550"),
    (r"myeloid leuk|myelogenous leuk|acute myelo", "HP:0004808"), (r"leuk", "HP:0001909"),
    (r"non-?hodgkin", "HP:0012539"), (r"hodgkin", "HP:0012189"), (r"lymphoma", "HP:0002665"),
    (r"myeloma", "HP:0006775"), (r"myelodysplas", "HP:0002863"), (r"neuroblastoma", "HP:0003006"),
    (r"hepatoblastoma", "HP:0002884"), (r"nephroblastoma|wilms", "HP:0002667"), (r"retinoblastoma", "HP:0009919"),
    (r"melanoma", "HP:0002861"), (r"basal cell", "HP:0002671"), (r"pheochromocytoma", "HP:0002666"),
    (r"paraganglioma", "HP:0002668"), (r"hepatocellular", "HP:0001402"), (r"cholangio", "HP:0030153"),
    (r"phyllodes", "HP:0100013"), (r"in situ", None)]
TOPOGRAPHY = [
    (r"breast", "HP:0003002", "HP:0100013"), (r"lung|bronch", "HP:0030078", "HP:0100526"),
    (r"colon|rect|colorect", "HP:0003003", "HP:0003003"), (r"stomach|gastric", "HP:0033770", "HP:0006753"),
    (r"pancrea", "HP:0006725", "HP:0002894"), (r"prostate", "HP:0012125", "HP:0012125"),
    (r"ovar", "HP:0025318", "HP:0025318"), (r"kidney|renal", "HP:0005584", "HP:0005584"),
    (r"thyroid", "HP:0002890", "HP:0100031"), (r"endometri|corpus uteri|uter", "HP:0012114", "HP:0012114"),
    (r"cervix", "HP:0030079", "HP:0030079"), (r"bladder", "HP:0002862", "HP:0002862"),
    (r"esophag|oesophag", "HP:0011459", "HP:0011459"), (r"liver", "HP:0001402", "HP:0002896"),
    (r"skin", "HP:0002860", "HP:0008069"), (r"brain|cerebr|nervous|spinal", "HP:0100006", "HP:0100006"),
    (r"testi", "HP:0010788", "HP:0010788"), (r"larynx", "HP:0100605", "HP:0100605"),
    (r"bone", "HP:0010622", "HP:0010622"), (r"soft tissue|connective", "HP:0030448", "HP:0030448"),
    (r"adrenal", "HP:0100631", "HP:0100631")]
CARCINOMA = re.compile(r"carcinoma|adenocarcinoma|cancer", re.I)
LFS_SPECTRUM = {"HP:0003002", "HP:0030448", "HP:0002669", "HP:0002859", "HP:0100243", "HP:0012034", "HP:0100244",
                "HP:0012254", "HP:0006765", "HP:0012570", "HP:0200058", "HP:0100697", "HP:0006744", "HP:0030392",
                "HP:0200022", "HP:0012174", "HP:0009592", "HP:0002885", "HP:0002888", "HP:0033681", "HP:0009733",
                "HP:0100006", "HP:0010622"}
LYNCH = ("HP:0003003", "HP:0012114", "HP:0100833", "HP:0100516")
HBOC_ANY = ("HP:0025318", "HP:0002894")
BREAST, PROSTATE = "HP:0003002", "HP:0012125"
RULE_GENES = {"Chompret (Li-Fraumeni)": ["TP53"], "Amsterdam II-style (Lynch)": ["EPCAM", "MLH1", "MSH2", "MSH6", "PMS2"],
              "NCCN-style (hereditary breast and ovarian cancer)": ["BRCA1", "BRCA2", "PALB2", "TP53"]}
DEGREES = ((r"great|cousin", 3), (r"half|grand|aunt|uncle|niece|nephew", 2),
           (r"mother|father|parent|brother|sister|sibling|son|daughter|child", 1))
SIBLING = re.compile(r"brother|sister|sibling", re.I)
AGE = re.compile(r"(?:\bat\b|\bage\b|\baged\b|,)?\s*(\d{1,3})\s*(?:y(?:ea)?rs?|y/?o)?(?:\s*old)?\s*$", re.I)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def degree(relative: str) -> int | None:
    return next((d for pat, d in DEGREES if re.search(pat, relative or "", re.I)), None)


def kinship(modes: set[str], deg: int | None, sibling: bool = False) -> float:
    k = 0.5 ** (deg or 2)
    out = []
    for m in modes or {None}:
        if m == RECESSIVE:
            out.append(0.25 if sibling else 0.05 if deg is None else 0.0)
        elif m == DOMINANT:
            out.append(k)
        else:
            out.append(0.5 * k)
    return max(out)


def tumour_term(morphology: str, topography: str) -> str | None:
    m, t = (morphology or "").lower(), (topography or "").lower()
    if not m and not t:
        return None
    for pat, hpo in MORPHOLOGY:
        if re.search(pat, m):
            if hpo is None:
                break
            return hpo
    if re.search(r"squamous", m) and not re.search(r"lung|esophag|oesophag|cervix|skin", t):
        return "HP:0002860"
    for pat, carcinoma, other in TOPOGRAPHY:
        if re.search(pat, t):
            return carcinoma if CARCINOMA.search(m) or not m else other
    return "HP:0002664"


def relatives(family_history, ont=None) -> list[dict]:
    if not family_history:
        return []
    items = family_history if isinstance(family_history, list) else [
        dict(zip(("relative", "cancer"), [x.strip() for x in part.split(":", 1)])) if ":" in part else {"cancer": part.strip()}
        for part in re.split(r";|\n", str(family_history)) if part.strip()]
    out = []
    for x in items:
        who, cancer, age = str(x.get("relative") or "").strip(), str(x.get("cancer") or "").strip(), num(x.get("age"))
        if age is None and (m := AGE.search(cancer)):
            age, cancer = num(m.group(1)), cancer[: m.start()].strip(" ,")
        terms = [t for t in (ont.lookup(n) if ont else None for n in x.get("terms", [])) if t] or (
            [ont.lookup(cancer)] if ont and ont.lookup(cancer) else [])
        if not terms and (t := tumour_term(cancer, cancer) if cancer else None):
            terms = [t]
        if terms:
            out.append({"relative": who, "degree": degree(who), "sibling": bool(SIBLING.search(who)), "terms": terms,
                        "age": age})
    return out


def chompret_reason(patient: list[dict], close: list[dict]) -> str:
    spectrum = [t for t in patient if t["hpo"] in LFS_SPECTRUM]
    early = [t for t in spectrum if t["age"] is not None and t["age"] < 46]
    ages = [t["age"] for t in patient if t["age"] is not None]
    if any(t["hpo"] in ("HP:0006744", "HP:0030392", "HP:0200022") for t in patient):
        return "adrenocortical carcinoma or choroid plexus tumour, at any age"
    if any(t["hpo"] == BREAST and t["age"] is not None and t["age"] < 31 for t in patient):
        return "breast cancer before 31"
    # distinct kinds of spectrum tumour: two terms for one tumour (astrocytoma, glioblastoma) count once
    kinds = {t.get("kind", t["hpo"]) for t in spectrum}
    if len(kinds) >= 2 and kinds - {BREAST} and ages and min(ages) < 46:
        return "two or more Li-Fraumeni tumours, the first before 46"
    if early:
        breast = any(t["hpo"] == BREAST for t in early)
        for q in close:
            hits = [t for t in q["terms"] if t in LFS_SPECTRUM and not (breast and t == BREAST)]
            age = q.get("age")
            if hits and ((age is not None and age < 56) or len(q["terms"]) >= 2):
                return ("a Li-Fraumeni tumour before 46 and a first- or second-degree relative with one before 56 or with "
                        "several tumours")
    return ""


def rules(ont, tumours: list[str], family: list[dict], age=None, ages=None) -> list[dict]:
    # ages: the age stated with each of the patient's tumours (else the patient's age)
    age, ages = num(age), ages or {}
    under = lambda t, roots: any(a in roots for a in ont.ancestors(t))

    def spec(t):
        hits = [a for a in ont.ancestors(t) if a in LFS_SPECTRUM]
        return max(hits, key=lambda a: len(ont.ancestors(a))) if hits else t
    me = [{"hpo": t, "age": num(ages[t]) if t in ages else age} for t in tumours]
    rel = [x for x in family or [] if x.get("terms")]
    close = [x for x in rel if x.get("degree") in (1, 2)]
    people = [[(t["hpo"], t["age"]) for t in me]] + [[(t, x.get("age")) for t in x["terms"]] for x in close]
    out = []
    def kind(t):
        hits = [a for a in ont.ancestors(t) if a in LFS_SPECTRUM]
        return min(hits, key=lambda a: len(ont.ancestors(a))) if hits else t
    reason = chompret_reason([dict(t, hpo=spec(t["hpo"]), kind=kind(t["hpo"])) for t in me],
                             [dict(x, terms=[spec(t) for t in x["terms"]]) for x in close])
    if reason:
        out.append({"rule": "Chompret (Li-Fraumeni)", "reason": reason})
    lynch = [p for p in people if any(under(t, LYNCH) for t, _ in p)]
    if (len(lynch) >= 3 and any(x.get("degree") == 1 and any(under(t, LYNCH) for t in x["terms"]) for x in close)
            and any(a is not None and a < 50 for p in lynch for t, a in p if under(t, LYNCH))):
        out.append({"rule": "Amsterdam II-style (Lynch)",
                    "reason": "three or more Lynch-spectrum cancers among the patient and close relatives, one in a "
                              "first-degree relative and one before 50"})
    near = [[(t["hpo"], t["age"]) for t in me]] + [[(t, x.get("age")) for t in x["terms"]] for x in rel if x.get("degree") in (1, 2, 3)]
    first = [[(t["hpo"], t["age"]) for t in me]] + [[(t, x.get("age")) for t in x["terms"]] for x in rel if x.get("degree") == 1]
    bp = sum(under(t, (BREAST, PROSTATE)) for p in near for t, _ in p)
    if any(under(t, HBOC_ANY) for p in near for t, _ in p):
        why = "ovarian or pancreatic cancer in the patient or a relative up to third degree"
    elif any(under(t, (BREAST,)) and a is not None and a <= 50 for p in first for t, a in p):
        why = "breast cancer at 50 or younger in the patient or a first-degree relative"
    elif bp >= 3:
        why = "three or more breast or prostate cancers among the patient and relatives up to third degree"
    else:
        why = ""
    if why:
        out.append({"rule": "NCCN-style (hereditary breast and ovarian cancer)", "reason": why})
    return [dict(x, genes=RULE_GENES[x["rule"]]) for x in out]
