"""Image context for cancer predisposition: one upload section per kind of image, each with its own prompt.

A vision model describes the images of each section as a specialist would (findings, not diagnoses). Three things
make it oncology-specific (team meeting of 28 Nov 2026: one section per image type, a detailed prompt for each,
prompts that follow the suspected diseases, and comparison of scans taken at different times):

1. Sections. CT, MRI, PET or ultrasound scans; pathology slides (H&E and immunohistochemistry); blood smear or bone
   marrow; skin and body photographs; endoscopy; eye examination. Each section has a specialist role, what to go
   through, and oncology rules (count and size every tumour; say whether tumours are bilateral or multifocal; read
   immunohistochemistry against the internal control; count polyps). Findings a pathologist uses to raise an inherited
   cause come from published reviews (cited in SECTIONS).
2. A checklist from the leading syndromes. After a first analysis of the note, the features of the leading cancer
   predisposition syndromes that this kind of image can show (HPO annotations, most frequent first) are asked about
   one by one: present, absent or cannot assess. Features of several syndromes are asked together, and the model is
   told most patients have none, so a checklist cannot by itself point at one syndrome. An answer "present" or
   "absent" becomes that HPO finding directly (no text matching needed).
3. Prior scans. A scan section can hold a prior study with its date. The model compares each lesion with the prior
   (new, larger, stable, smaller, resolved), calling growth only at RECIST 1.1's threshold (at least a 20% and 5 mm
   increase in the longest diameter; Eisenhauer et al., Eur J Cancer 2009, PMID 19097774). A new lesion in another
   organ is a finding of its own (a second tumour).

4. Kind check, consensus and body part (as in the parent repo's image context, here limited to what matters for
   cancer). Before describing, the model is asked what kind of image it is; a section whose images are clearly of
   another kind (a skin photograph in the scan section) is not described. Each section is described IMAGE_SAMPLES
   times (default 3, 1 in the public demo; the extra ones at temperature 0.7 with a fixed seed) and only the findings at least IMAGE_AGREE
   of them report are kept (default 2: on MedPix, 2 of 5 raised both precision and recall over one description).
   Findings must be ones this kind of image can show (section_terms: tumours and the organs of the section), and for
   scans and pathology with a tissue or body part entered, findings that name another place are dropped.

Every image finding is weighted by its section's reliability (the chance it is real): the likelihood ratio is mixed
toward 1 (onco.ranker.mix). Only the scan section's value was measured (parent repo, MedPix: about 20% of a small
vision model's findings matched the radiologist's); the other sections use the same value until they are measured.
Image findings never meet a referral criterion on their own (onco.engine.trusted).
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
from collections import Counter
from dataclasses import dataclass, field

# reliability by section (chance an image finding is real). "scan" was measured in the parent repo (MedPix, precision
# against the radiologist about 0.2, results/compare); the others are not measured yet and use the same value
RELIABILITY = {"scan": 0.2, "pathology": 0.2, "blood": 0.2, "skin": 0.2, "endoscopy": 0.2, "eye": 0.2}
MEASURED = {"scan"}
CHECKLIST_SIZE = 12          # features asked per section
CONFIDENCE = {"possible": 1, "probable": 2, "definite": 3}
# descriptions per section; 1 turns the consensus off. The public demo describes once: each request counts against
# the image model's free-tier limits
SAMPLES = int(os.environ.get("IMAGE_SAMPLES", "1" if os.environ.get("PUBLIC_DEMO") == "1" else "3"))
AGREE = int(os.environ.get("IMAGE_AGREE", "2"))         # a finding is kept when at least this many report it
SAMPLE_TEMPERATURE = 0.7
CHECK_KIND = os.environ.get("IMAGE_CHECK_KIND", "1") != "0"

# section -> what it is, who reads it, what to go through, oncology rules, and which part of HPO its checklist comes from
SECTIONS = {
    "scan": {
        "title": "CT, MRI, PET or ultrasound",
        "help": "Scans of any body part. Add a prior scan of the same region to compare.",
        "modalities": ["CT", "MRI", "PET-CT", "Ultrasound", "X-ray", "Mammogram"],
        "role": "an experienced, board-certified radiologist who reports oncology imaging",
        "parts": "the body region and every organ in the field of view; each organ's size, shape, symmetry and "
                 "density / signal / echogenicity; every mass, nodule or cyst with its organ, side, size (longest "
                 "diameter), margins, enhancement and effect on nearby structures; lymph nodes; bones",
        "rules": ["Count the tumours, masses and nodules and give each one's organ, side and longest diameter when the "
                  "image lets you estimate it.",
                  "Say whether tumours are bilateral (both kidneys, both adrenals, both breasts) or multifocal (more "
                  "than one in one organ): this matters for inherited cancer.",
                  "Before calling something a mass, check whether it is a normal structure, a cyst, a vessel or bowel.",
                  "Use the patient's left and right. On axial and coronal images the patient's right is on the left "
                  "of the image."],
        "roots": ["HP:0002664", "HP:0000119", "HP:0000818", "HP:0000924", "HP:0012443", "HP:0001626", "HP:0002086",
                  "HP:0025031"],
        "not": ["HP:0001574", "HP:0001871", "HP:0000478"],
        "prior": True,
    },
    "pathology": {
        "title": "Pathology slides",
        "help": "H&E or immunohistochemistry of a tumour or polyp. Say the stain and the tissue if you know them.",
        "modalities": ["H&E", "Immunohistochemistry", "Cytology"],
        "role": "an experienced, board-certified surgical pathologist",
        "parts": "the stain and magnification; the tissue and the tumour's growth pattern and architecture; cells, "
                 "nuclei and cytoplasm; mitoses, necrosis, inflammation (tumour-infiltrating lymphocytes); the "
                 "background tissue; for immunohistochemistry, the marker, whether tumour nuclei or cytoplasm stain, "
                 "and whether the internal control (normal cells, lymphocytes, stroma) stains",
        "rules": ["On immunohistochemistry, call a protein lost only when tumour cells do not stain while the internal "
                  "control in the same field does. Say 'retained' when tumour cells stain, and 'cannot assess' when "
                  "there is no internal control.",
                  "Name the morphological clues pathologists use to raise an inherited cause when you see them: "
                  "tumour-infiltrating lymphocytes, mucinous or medullary growth, Crohn-like reaction (mismatch "
                  "repair deficiency); eosinophilic cells with cytoplasmic vacuoles or inclusions (SDH-deficient "
                  "tumours); large nucleoli with perinucleolar halos (fumarate hydratase deficiency); rhabdoid cells; "
                  "sebaceous differentiation; hamartomatous polyp architecture (the MSI-associated histology of the "
                  "Revised Bethesda guidelines, Umar et al., J Natl Cancer Inst 2004; SDH-deficient renal cell "
                  "carcinoma, Williamson et al., Mod Pathol 2015).",
                  "Describe tissue as a pathologist would; give sizes only against a scale bar."],
        "roots": ["HP:0002664"],
        "not": [],
        "prior": False,
    },
    "blood": {
        "title": "Blood smear or bone marrow",
        "help": "Peripheral blood film or bone marrow aspirate or biopsy.",
        "modalities": ["Blood smear", "Bone marrow aspirate", "Bone marrow biopsy"],
        "role": "an experienced, board-certified haematopathologist",
        "parts": "the stain and magnification; red cells (size, shape, colour, inclusions), white cells (count "
                 "impression, maturation, blasts, dysplasia), platelets (number impression, size); in marrow: "
                 "cellularity, each lineage, blasts, dysplasia, fibrosis, infiltration",
        "rules": ["Count blasts per 100 cells when you can; say 'cannot assess' when the field is too small.",
                  "Name dysplasia by lineage (hypolobated or hypogranular neutrophils, micromegakaryocytes, ring "
                  "sideroblasts on iron stain) and macrocytosis or cytopenia when you see them: inherited marrow "
                  "failure and leukaemia predisposition often show these first (Fanconi anaemia, GATA2, telomere "
                  "biology disorders, DDX41; West & Churpek, Hematology ASH Educ 2017, PMID 29222240)."],
        "roots": ["HP:0001871", "HP:0001909"],
        "not": [],
        "prior": False,
    },
    "skin": {
        "title": "Skin and body photographs",
        "help": "Photos of skin lesions, the face, lips and mouth, hands or the whole body.",
        "modalities": ["Clinical photograph", "Dermoscopy"],
        "role": "an experienced, board-certified dermatologist and clinical geneticist",
        "parts": "the body part shown; each skin lesion's type (macule, papule, nodule, plaque), colour, size, "
                 "number, shape, border and distribution; pigmentation of lips, mouth and mucosa; the face, hands, "
                 "feet and nails",
        "rules": ["Count lesions of one kind (for example 'more than six cafe-au-lait spots, the largest about 2 cm') "
                  "and say where they are (axillary or inguinal freckling, facial papules, lips).",
                  "Use dermatological terms. Skin signs of inherited cancer include cafe-au-lait spots and freckling, "
                  "neurofibromas, facial papules (trichilemmomas, fibrofolliculomas, angiofibromas), sebaceous "
                  "tumours, cutaneous leiomyomas, palmar or plantar pits, multiple basal cell carcinomas, and "
                  "pigmented spots of the lips and mouth (Andersen et al., Acta Derm Venereol 2021; Carley et al., "
                  "Curr Genet Med Rep 2022, PMID 36213090).",
                  "Describe what the photograph shows, not the person's identity."],
        "roots": ["HP:0001574", "HP:0000271", "HP:0001155"],
        "not": ["HP:0000478", "HP:0000164", "HP:0002011"],
        "prior": False,
    },
    "endoscopy": {
        "title": "Endoscopy",
        "help": "Colonoscopy, upper GI endoscopy or capsule images.",
        "modalities": ["Colonoscopy", "Upper GI endoscopy", "Capsule endoscopy"],
        "role": "an experienced, board-certified gastroenterologist and endoscopist",
        "parts": "the segment shown; the mucosa (colour, pattern, vessels); each polyp or mass with size, shape "
                 "(sessile, pedunculated, flat), surface and location; the polyp count",
        "rules": ["Estimate the number of polyps in view (for example 5, 10, 20, 100 or more): ten or more adenomas, "
                  "or any hamartomatous polyps, raise a polyposis syndrome (Syngal et al., ACG guideline, Am J "
                  "Gastroenterol 2015, PMID 25645574).",
                  "Name the segment if the image shows it."],
        "roots": ["HP:0011024"],
        "not": [],
        "prior": False,
    },
    "eye": {
        "title": "Eye examination",
        "help": "Fundus photographs, slit lamp or OCT.",
        "modalities": ["Fundus photograph", "Slit lamp", "OCT"],
        "role": "an experienced, board-certified ophthalmologist",
        "parts": "the optic disc, vessels, macula and each quadrant of the retina; on slit lamp: lids, conjunctiva, "
                 "cornea, iris, lens",
        "rules": ["Name pigmented or vascular retinal lesions with their number, size (in disc diameters) and location: "
                  "retinal pigment epithelium hypertrophy, retinal hamartomas, retinal capillary haemangioblastomas, "
                  "and iris nodules are signs of inherited cancer syndromes.",
                  "Say which eye it is if the image shows it."],
        "roots": ["HP:0000478"],
        "not": ["HP:0100886"],
        "prior": False,
    },
}

SYSTEM = """You are {role}. You write the findings section of a report for a clinician who cannot see the images. \
Software turns each finding into a standard phenotype term (Human Phenotype Ontology) and uses it as evidence about \
inherited cancer, so exact wording matters as much as accurate looking, and a finding you are not sure of does more \
harm than one you leave out.

How to look:
- Examine the whole image before writing: everything in the field of view, both sides, and the edges.
- Compare left with right where there are two sides, and judge every size against what is normal for the patient's \
age and sex.
- Tell normal anatomy, normal variants and artefacts apart from disease.
- Use the clinical question and the checklist only to decide where to look most carefully. Report what the image \
shows, even if it does not fit them, and never report something because they expect it.
- If the image is limited (cropped, low resolution, a single slice, an unknown stain or sequence), say so and lower \
your confidence. Never describe what lies outside the image.

How to write:
- Describe what you see, not the disease behind it: never name a disease, syndrome or diagnosis.
- Use the standard terms of your field, one finding per item, each with its location, side and size.
- State absent findings plainly as "No ..." (for example "No adrenal mass").
- Put your certainty in the confidence field (definite, probable or possible), not in words such as "may represent".
- If nothing is abnormal, say so: an empty findings list with pertinent negatives is a valid answer.

Answer only with the JSON requested: no text before or after it."""

PROMPT = """{intro}{patient}{question}

Write the findings section of a report for {it}. Go through {it} systematically:
- technique: {technique}
- each part: {parts}
- findings: every abnormality, with location and side, size, appearance, and how sure you are
- pertinent negatives: important structures or features that look normal, or signs that are absent
{prior}{checklist}
Rules:{rules}
- Report only what you can see. Your pertinent negatives{and_checklist} must not contradict your findings.
- Reply with the JSON only.

Return only JSON:
{{"technique": "...",
  "findings": [{{"finding": "...", "location": "...", "size": "...", "confidence": "definite|probable|possible"{change}}}],
  "pertinent_negatives": ["..."]{checklist_key}{changes_key},
  "summary": "..."}}"""

PRIOR = """
Comparison with the prior study. Images marked "prior" are an earlier study of the same region ({dates}).
For every lesion in the current study, say whether it is new (not on the prior), larger, stable, smaller, or
resolved (on the prior, gone now). Call a lesion larger only when its longest diameter grew by at least 20% and at
least 5 mm (RECIST 1.1); smaller growth is stable. If the two studies are not comparable (different region, plane
or sequence), say so in the changes list and compare nothing.
"""
CHECKLIST = """
Checklist. For each feature below answer "present", "absent" or "cannot assess" (this kind of image cannot show
it, or the image is too limited). These are features of several conditions at once and most patients have none of
them; answer "present" only if you can point to it in the image:
{items}
"""


@dataclass
class SectionResult:
    section: str
    images: list[str]
    text: str                                   # findings as text, read by the note reader
    checklist: dict = field(default_factory=dict)     # HPO id -> present / absent / cannot assess
    changes: list = field(default_factory=list)       # prior comparison: [{"lesion", "change", "details"}]
    asked: list = field(default_factory=list)         # the checklist as asked: [{"id", "name"}]
    parsed: bool = True
    model: str = ""
    error: str = ""
    samples: list = field(default_factory=list)       # the other descriptions of the same images (consensus)
    agree: tuple = (1, 1)                             # (findings kept when reported by, of descriptions)
    dropped: list = field(default_factory=list)       # HPO ids dropped: not shown by this kind of image or elsewhere


PHYSIOLOGY = re.compile(r"physiology|function|behavio|metabolism|homeostasis|circulating|concentration", re.I)


def section_terms(ont, section: str) -> set[str]:
    # the HPO terms an image of this section can show: the section's roots, minus its excluded subtrees and, except for
    # blood, anything under a physiology or function term (hypertension, arrhythmia: not seen in an image)
    spec = SECTIONS[section]
    keep = set().union(*(ont.descendants(t) for t in spec["roots"] if t in ont.terms))
    drop = set().union(*(ont.descendants(t) for t in spec["not"] if t in ont.terms)) if spec["not"] else set()
    if section != "blood":
        heads = [t for t in keep if PHYSIOLOGY.search(ont.name(t))]
        drop |= set().union(*(ont.descendants(t) for t in heads)) if heads else set()
    return keep - drop


# a scan shows where a tumour is, not its histological type: the scan checklist keeps tumour terms that name a place
# or an appearance ("Neoplasm of the adrenal gland", "Renal cyst"); "Paraganglioma" or "Insulinoma" are for pathology
SCAN_OK = re.compile(r"^(neoplasm|abnormal|abnormality)\b|tumou?r|mass|cyst|nodul|hyperplas|enlarg|calcif|lesion|"
                     r"hypertroph|dilat|atrophy|ectasia|malformation|polyp|\bneoplasm\b", re.I)
# a histological type named by where it is ("Glomus jugular tumor", "Paraganglioma of head and neck") when HPO has no
# place-named ancestor for it
SCAN_PLACE = re.compile(r"\bof (the )?(head|neck)\b|\b(adrenal|extraadrenal|jugular|carotid|retroperitoneal|"
                        r"mediastinal)\b", re.I)
BY_SITE, BY_HISTOLOGY = "HP:0011793", "HP:0011792"     # Neoplasm by anatomical site, Neoplasm by histology
PLACE_NAME = re.compile(r"\bof the\b|^(renal|prostate|palate|spinal cord|bladder|ovarian|testicular) "
                        r"(neoplasm|tumou?r)$", re.I)
GENERIC = re.compile(r"by anatomical site|by histology|system|tract|^neoplasm$|tissue|of the abdomen|head and neck", re.I)
# histological tumour types a scan cannot name, asked as the mass they make instead
SCAN_AS = {"HP:0002666": "HP:0100631"}      # pheochromocytoma -> neoplasm of the adrenal gland
LAB_WORDS = re.compile(r"\b(level|concentration|circulating|serum|plasma|urine|urinary|activity|ratio|count|"
                       r"increased|decreased|elevated|reduced|deficiency|insufficiency|hormone|secretion)\b", re.I)
# skin photographs show the skin, face and mouth, not tumours of the spine or brain that HPO files under skin too
SKIN_NOT = re.compile(r"spinal|intracranial|choroid|cerebr|brain|meningi", re.I)

# where a pathology slide or scan comes from (the "Tissue or body part" field): words that name the same place in
# HPO terms or their ancestors, so the checklist asks only about tumours that tissue can show
REGIONS = {
    "adrenal": "adrenal|pheochromocytoma", "kidney": "renal|kidney", "renal": "renal|kidney",
    "colon": "colon|colorectal|intestin|bowel|rectal|rectum", "rectum": "colon|colorectal|intestin|bowel|rect",
    "bowel": "colon|colorectal|intestin|bowel|duoden", "intestine": "intestin|bowel|colon|duoden",
    "duodenum": "duoden|intestin|bowel", "stomach": "gastr|stomach", "gastric": "gastr|stomach",
    "breast": "breast|mammary", "ovary": "ovar", "uterus": "uter|endometri", "endometrium": "uter|endometri",
    "thyroid": "thyroid", "parathyroid": "parathyroid", "pituitary": "pituitar",
    "pancreas": "pancrea|insulin|gastrin", "liver": "hepat|liver", "lung": "lung|pulmon|bronch",
    "brain": "brain|cerebr|cerebell|glio|nervous system|medulloblast|menin", "spine": "spin|vertebr",
    "bone": "bone|osteo|skeletal", "skin": "skin|cutaneous|derm|nevus|melanom|basal cell", "heart": "cardi|heart",
    "prostate": "prostat", "testis": "testi", "bladder": "bladder|urothel", "soft tissue": "sarcoma|soft tissue",
    "marrow": "leuk|lymphom|myelo|marrow", "blood": "leuk|lymphom|myelo|marrow",
    "head and neck": "head|neck|jugular|carotid|paragangli", "neck": "neck|carotid|jugular|paragangli|thyroid",
}


def region_words(region: str | None):
    """A regex for the HPO words that name this tissue or body part, or None when it is empty or unknown."""
    text = " ".join(str(region or "").lower().split())
    parts = [v for k, v in REGIONS.items() if re.search(rf"\b{k}\b", text)]
    return re.compile(r"\b(?:" + "|".join(parts) + ")", re.I) if parts else None
ANYWHERE = re.compile(r"\b(?:" + "|".join(REGIONS.values()) + ")", re.I)


def at_place(ont, t, place) -> bool:
    """Whether term t can be at this place: its name or an ancestor's names the place, or none of them names any
    place (REGIONS) at all. "Peptic ulcer" is under "Abnormality of the stomach", so it is not at the heart."""
    names = [ont.name(t)] + [ont.name(u) for u in ont.ancestors(t) if u != t]
    return any(place.search(n) for n in names) or not any(ANYWHERE.search(n) for n in names)


BLOOD_OK = re.compile(r"anemia|anaemia|cytopenia|penia|macrocyt|dysplas|blast|leuk|myelo|marrow|hypocellular", re.I)


def scan_term(ont, t, ok, neo):
    """A histological tumour type as a scan can show it: the most specific place-named ancestor ("Renal cell
    carcinoma" -> "Renal neoplasm"), else the term when its name gives the place, else None."""
    if t in SCAN_AS:
        return SCAN_AS[t] if SCAN_AS[t] in ok else None
    site = ont.descendants(BY_SITE) - ont.descendants(BY_HISTOLOGY) if BY_SITE in ont.terms else set()
    up = [u for u in ont.ancestors(t) if u != t and u in site and u in ok and PLACE_NAME.search(ont.name(u))
          and not GENERIC.search(ont.name(u))]
    if up:
        return min(up, key=lambda u: (len(ont.descendants(u)), u))
    return t if SCAN_PLACE.search(ont.name(t)) else None


def checklist(r, section: str, diseases: list[str], known=(), exclude=frozenset(), n=CHECKLIST_SIZE,
              region=None) -> list[dict]:
    """Features of the given (leading) diseases that this kind of image can show, most frequent first, taking turns
    between the diseases so each gets its best features asked. known: HPO ids already recorded (not asked again).
    region: the tissue or body part the images show; for pathology and scans, tumours elsewhere are not asked."""
    ok, ont = section_terms(r.ont, section), r.ont
    neo = ont.descendants("HP:0002664") if "HP:0002664" in ont.terms else set()
    known = set(known)
    place = region_words(region) if section in ("pathology", "scan") else None
    lists = []
    for d in diseases:
        feats = []
        for a in sorted(r.db.annotations(d, exclude), key=lambda a: -a.freq):
            t = ont.resolve(a.hpo_id)
            if not t or a.negated or t not in ok or t in known or a.freq < 0.05:
                continue
            name = ont.name(t)
            # lab values are not seen in an image; the blood section keeps the cell-morphology ones
            if LAB_WORDS.search(name) and not (section == "blood" and BLOOD_OK.search(name)):
                continue
            if section == "scan" and t in neo and not SCAN_OK.search(name):
                t = scan_term(ont, t, ok, neo)
                if not t or t in known:
                    continue
            if section == "skin" and SKIN_NOT.search(name):
                continue
            if place and not at_place(ont, t, place):
                continue
            feats.append(t)
        lists.append(list(dict.fromkeys(feats)))
    out, seen = [], set()
    for i in range(max((len(x) for x in lists), default=0)):
        for feats in lists:
            if i < len(feats) and feats[i] not in seen and len(out) < n:
                seen.add(feats[i])
                out.append({"id": feats[i], "name": ont.name(feats[i])})
    return out


def details_text(age=None, sex=None) -> str:
    sex = (sex or "").lower()
    return (f"{age}-year-old {sex}." if age not in (None, "") and sex else f"Age {age}." if age not in (None, "") else
            f"Sex: {sex}." if sex else "")


def prompt(section: str, images: list[dict], age=None, sex=None, question="", items=()) -> tuple[str, str]:
    """(system, user) for one section's images. images: [{"path", "modality", "location", "when", "date"}]."""
    spec = SECTIONS[section]
    label = lambda img: ", ".join(x for x in (img.get("modality") or spec["title"], img.get("location") or "",
                                              ("prior, " + img["date"] if img.get("date") else "prior")
                                              if img.get("when") == "prior" else
                                              ("current, " + img["date"] if img.get("date") else "")) if x)
    if len(images) == 1:
        intro, it = f"This is one image: {label(images[0])}.", "this image"
    else:
        intro, it = (f"These are {len(images)} images from one patient:\n"
                     + "\n".join(f"{i}. {label(img)}" for i, img in enumerate(images, 1))), "these images"
    pt = details_text(age, sex)
    q = " ".join(str(question or "").split())[:1500]
    priors = [img for img in images if img.get("when") == "prior"]
    has_prior = spec["prior"] and priors and len(priors) < len(images)
    dates = ", ".join(x for x in [img.get("date") for img in priors] if x) or "date not given"
    technique = {"scan": "modality, plane, sequence or contrast phase, image quality and limitations",
                 "pathology": "stain (H&E or the immunohistochemistry marker), magnification, quality",
                 "blood": "smear or marrow, stain, magnification, quality",
                 "skin": "body part, lighting, scale, quality",
                 "endoscopy": "segment, preparation quality",
                 "eye": "which eye, kind of image, quality"}[section]
    user = PROMPT.format(
        intro=intro, patient=f"\nPatient: {pt}" if pt else "", question=f"\nClinical question: {q}" if q else "",
        it=it, technique=technique, parts=spec["parts"], prior=PRIOR.format(dates=dates) if has_prior else "",
        checklist=CHECKLIST.format(items="\n".join(f"{i}. {x['name']}" for i, x in enumerate(items, 1))) if items else "",
        rules="".join(f"\n- {r}" for r in spec["rules"]), and_checklist=" and checklist answers" if items else "",
        change=', "change": "new|larger|stable|smaller|resolved|no prior"' if has_prior else "",
        checklist_key=(',\n  "checklist": {' + ", ".join(f'"{i}": "present|absent|cannot assess"'
                                                        for i in range(1, len(items) + 1)) + "}") if items else "",
        changes_key=(',\n  "changes": [{"lesion": "...", "change": "new|larger|stable|smaller|resolved", '
                     '"details": "..."}]') if has_prior else "")
    return SYSTEM.replace("{role}", spec["role"]), user


def reply_json(raw: str) -> dict | None:
    # the last JSON object in the reply that has a findings list (models that think aloud can write a draft first)
    for m in reversed(list(re.finditer(r"\{", raw or ""))):
        tail = raw[m.start():]
        for end in [i + 1 for i, ch in enumerate(tail) if ch == "}"][::-1][:40]:
            try:
                obj = json.loads(tail[:end])
            except ValueError:
                continue
            if isinstance(obj, dict) and ("findings" in obj or "checklist" in obj):
                return obj
    return None


def parse(section: str, raw: str, items=(), min_confidence="possible") -> SectionResult:
    obj = reply_json(raw)
    res = SectionResult(section, [], "", parsed=obj is not None)
    if obj is None:
        return res
    lines = []
    for f in obj.get("findings") or []:
        if isinstance(f, str):
            f = {"finding": f}
        if not isinstance(f, dict) or not str(f.get("finding") or "").strip():
            continue
        conf = str(f.get("confidence") or "possible").strip().lower()
        if CONFIDENCE.get(conf, 1) < CONFIDENCE.get(min_confidence, 1):
            continue
        change = str(f.get("change") or "").strip().lower()
        if change == "resolved":            # gone now: not a finding of the current study
            continue
        loc, size = str(f.get("location") or "").strip(), str(f.get("size") or "").strip()
        lines.append(f"- {str(f['finding']).strip()}" + (f" ({loc})" if loc else "") + (f", {size}" if size else "")
                     + (f" [{change}]" if change and change != "no prior" else ""))
    neg = obj.get("pertinent_negatives") or []
    neg = [neg] if isinstance(neg, str) else neg if isinstance(neg, list) else []
    # only negatives written as "No ..." are kept ("kidneys normal" names no finding to mark absent), each on its own
    # line so a "No ..." never negates the next finding
    neg = [str(x).strip().rstrip(".") + "." for x in neg if re.match(r"(?i)\s*no\s", str(x))]
    res.text = "\n".join(lines + neg)
    ans = obj.get("checklist") or {}
    if isinstance(ans, dict):
        for k, v in ans.items():
            i = int(k) - 1 if str(k).strip().isdigit() else None
            if i is not None and 0 <= i < len(items):
                v = str(v).strip().lower()
                res.checklist[items[i]["id"]] = ("present" if v.startswith("present") else "absent"
                                                 if v.startswith("absent") else "cannot assess")
    res.asked = list(items)
    for x in obj.get("changes") or []:
        if isinstance(x, dict) and x.get("lesion"):
            res.changes.append({"lesion": str(x["lesion"]).strip(), "change": str(x.get("change") or "").strip().lower(),
                                "details": str(x.get("details") or "").strip()})
    return res


def _read_one(res: SectionResult, read) -> tuple[list[str], list[str], dict[str, str]]:
    """(present, absent, quotes) from one description: its free text read like a note, plus its checklist answers."""
    present, absent, quotes = [], [], {}
    label = SECTIONS[res.section]["title"]
    for f in (read(res.text) if res.text else []):
        st = getattr(f.status, "value", f.status)
        if st in ("present", "absent"):
            (present if st == "present" else absent).append(f.hpo_id)
            quotes.setdefault(f"{f.hpo_id}|{st}", f"{label}: {f.evidence}")
    names = {x["id"]: x["name"] for x in res.asked}
    for t, v in res.checklist.items():
        if v == "present" and t not in present:
            present.append(t)
            quotes[f"{t}|present"] = f"{label}, checklist: {names.get(t, t)} present"
        elif v == "absent" and t not in present and t not in absent:
            absent.append(t)
            quotes[f"{t}|absent"] = f"{label}, checklist: {names.get(t, t)} absent"
    return present, [t for t in absent if t not in present], quotes


_TERMS = {}


def fits_image(ont, section: str, t: str, region=None) -> bool:
    """Whether HPO term t is something this kind of image can show (section_terms) and, for scans and pathology with
    a tissue or body part, not a finding at another place (at_place: an adrenal scan does not report a breast tumour
    or a peptic ulcer). A term that names no place, itself or through its ancestors, is kept."""
    key = (id(ont), section)
    if key not in _TERMS:
        _TERMS[key] = section_terms(ont, section)
    t = ont.resolve(t) if hasattr(ont, "resolve") else t
    if not t or t not in _TERMS[key]:
        return False
    place = region_words(region) if section in ("pathology", "scan") else None
    if place is None:
        return True
    return at_place(ont, t, place)


def findings(res: SectionResult, read, ont=None, region=None) -> tuple[list[str], list[str], dict[str, str]]:
    """(present HPO ids, absent HPO ids, quotes) from one section's result. read(text) -> hoofbeats findings (the note
    reader). A checklist answer gives its HPO finding directly; the free text is read like a note.
    With several descriptions (res.samples), a finding is kept when at least AGREE of them report it with the same
    status. With ont, findings this kind of image cannot show, or that name a place other than region, are dropped
    (res.dropped), and absent findings are kept only when a region is given: without one nothing says which organs
    the image shows, and a vision model answers "absent" for organs outside it (Sol run, Carney CT: pituitary and
    palate called absent on an abdominal scan)."""
    runs = [_read_one(x, read) for x in [res] + [x for x in res.samples if x.parsed]]
    need = min(AGREE, len(runs)) if len(runs) > 1 else 1
    res.agree = (need, len(runs))
    votes = Counter((t, st) for p, a, _ in runs for st, ts in (("present", set(p)), ("absent", set(a))) for t in ts)
    present = [t for t in dict.fromkeys(t for p, _, _ in runs for t in p) if votes[(t, "present")] >= need]
    absent = [t for t in dict.fromkeys(t for _, a, _ in runs for t in a)
              if votes[(t, "absent")] >= need and t not in present]
    if ont is not None:
        res.dropped = [t for t in present + absent if not fits_image(ont, res.section, t, region)]
        if not str(region or "").strip():
            absent = []
        present = [t for t in present if t not in res.dropped]
        absent = [t for t in absent if t not in res.dropped]
    quotes = {}
    for _, _, q in runs:
        for k, v in q.items():
            if k.split("|")[0] in present + absent:
                quotes.setdefault(k, v)
    return present, absent, quotes


# ------------------------------------------------------------------ the vision model
def vision_model():
    """The image model: VISION_MODEL at VISION_ENDPOINT (a model on this computer, for real patients), or Gemini's
    free tier in the public demo (PUBLIC_DEMO=1 and GEMINI_API_KEY; published or synthetic images only). None when
    neither is set. Uses the parent repo's client (hoofbeats.llm.MedGemma), with its reply cache."""
    try:
        from .reader import _hoofbeats
        _hoofbeats()
        from hoofbeats.llm import MedGemma
    except (SystemExit, ImportError):
        return None
    extra = json.loads(os.environ["VISION_EXTRA"]) if os.environ.get("VISION_EXTRA") else {}
    key = os.environ.get("VISION_API_KEY") or None
    if os.environ.get("VISION_MODEL"):
        model, endpoint = os.environ["VISION_MODEL"], os.environ.get("VISION_ENDPOINT",
                                                                       "http://127.0.0.1:8000/v1/chat/completions")
    elif os.environ.get("PUBLIC_DEMO") == "1" and os.environ.get("GEMINI_API_KEY"):
        model = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
        endpoint = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
        key, extra = key or os.environ["GEMINI_API_KEY"], extra or {"reasoning_effort": "low"}
    else:
        return None
    llm = MedGemma(model, endpoint, max_new_tokens=4096, timeout=float(os.environ.get("VISION_TIMEOUT", "300")),
                   vision=True, api_key=key, extra=extra, cache_dir=os.environ.get("VISION_CACHE", "results/llm_cache"))
    # a real patient's images go only to a model on this computer; the public demo holds published images only
    if not llm.is_local and os.environ.get("PUBLIC_DEMO") != "1":
        return None
    return llm


# what kind of image each section takes (the answers of KIND_PROMPT); a gross specimen, endoscopy or eye picture can
# also look like a photograph
KINDS = {"scan": {"radiology"}, "pathology": {"microscopy", "photo"}, "blood": {"microscopy"}, "skin": {"photo"},
         "endoscopy": {"endoscopy", "photo"}, "eye": {"eye", "photo"}}
KIND_NAMES = {"radiology": "a scan or X-ray", "microscopy": "a microscope slide", "photo": "a photograph",
              "endoscopy": "an endoscopy image", "eye": "an eye examination image"}
KIND_PROMPT = """What kind of medical image is this? Answer with one word from this list:
radiology (X-ray, CT, MRI, PET, ultrasound, mammogram), microscopy (histology, immunohistochemistry, cytology, blood
smear, bone marrow), photo (a photograph of a person's face, skin, mouth or body), endoscopy, eye (fundus photograph,
slit lamp, OCT), other.
Reply with the one word only."""


def image_kind(llm, images: list[dict]) -> str:
    """The kind of the section's first current image as the model sees it, or "" when it does not say."""
    first = next((x for x in images if x.get("when") != "prior"), images[0])
    raw = llm.chat(KIND_PROMPT, "", images=(first["path"],))
    words = re.findall(r"[a-z]+", str(raw or "").lower())
    return next((w for w in words if w in KIND_NAMES or w == "other"), "")


def why_failed(e: BaseException) -> str:
    """A failed request to the image model, in words the page can show."""
    msg = str(e)
    if type(e).__name__ == "QuotaExhausted":
        return ("the image model's free daily limit is used up; try again after the daily reset" if "daily" in msg
                else "the image model's rate limit was reached; try again in a minute")
    if "no reply within" in msg or "cannot reach" in msg or "connection" in msg:
        return "the image model could not be reached in time; try again"
    m = re.search(r"HTTP (\d{3})", msg)
    if m:
        return (f"the image model refused the request (HTTP {m.group(1)}"
                + ("; check the model name and API key" if m.group(1) in ("400", "401", "403", "404") else "") + ")")
    return f"the image model failed ({type(e).__name__})"


def describe(llm, section: str, images: list[dict], age=None, sex=None, question="", items=(),
             samples=None, check_kind=None) -> SectionResult:
    """One request per section (its images together, current and prior), repeated `samples` times (default SAMPLES)
    for the consensus in findings(). A section whose images are clearly another kind of image is not described."""
    system, user = prompt(section, images, age, sex, question, items)
    paths = tuple(img["path"] for img in images)
    fail = lambda why: SectionResult(section, list(paths), "", parsed=False, model=getattr(llm, "model", ""), error=why)
    try:
        kind = image_kind(llm, images) if (CHECK_KIND if check_kind is None else check_kind) else ""
        if kind in KIND_NAMES and kind not in KINDS[section]:
            return fail(f"the images look like {KIND_NAMES[kind]}, not {SECTIONS[section]['title']}; upload them in "
                        "the matching section")
        raw = llm.chat(user, system, images=paths)
        extra = []
        for k in range(1, max(1, SAMPLES if samples is None else samples)):
            smp = copy.copy(llm)
            smp.extra = {**(getattr(llm, "extra", None) or {}), "temperature": SAMPLE_TEMPERATURE, "seed": k}
            extra.append(smp.chat(user, system, images=paths))
    except (Exception, SystemExit) as e:   # the page says the images were not described, and ranks without them
        print(f"[images] {section}: {type(e).__name__}: {e}", file=sys.stderr)
        return fail(why_failed(e))
    res = parse(section, raw, items)
    res.images, res.model = list(paths), getattr(llm, "model", "")
    res.samples = [parse(section, x, items) for x in extra]
    if not res.parsed:
        res.error = "the image model's reply was not the JSON asked for"
    return res
