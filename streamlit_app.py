from __future__ import annotations

import html
import json
import os
import re
import time
from pathlib import Path
from urllib.parse import quote as urlquote

import streamlit as st

from onco.cases import HPO_RELEASE, STORE_RELEASE, download, from_profile
from onco.engine import Engine, text as summary
from onco.predisposition import relatives_from_text

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("ONCO_DATA", ROOT / "data"))
PUBLIC_DEMO = os.environ.get("PUBLIC_DEMO") == "1"
RELATIVES = ["mother", "father", "sister", "brother", "daughter", "son", "maternal grandmother", "maternal grandfather",
             "paternal grandmother", "paternal grandfather", "maternal aunt", "maternal uncle", "paternal aunt",
             "paternal uncle", "half-sister", "half-brother", "niece", "nephew", "cousin"]
ONCOLOGY_EXAMPLES = {"examples/published/li_fraumeni.json": "Breast cancer and sarcomas from 28; daughter with rhabdomyosarcoma",
                     "examples/published/carney_complex.json": "Cardiac myxoma, Cushing syndrome, lip pigmentation",
                     "examples/published/men2a.json": "Thyroid nodule, high calcitonin, pheochromocytoma",
                     "examples/published/men1.json": "Pituitary macroadenoma, gastrinoma, thymoma",
                     "examples/published/peutz_jeghers.json": "Lip and mouth freckles, hamartomatous polyps",
                     "examples/published/rhabdoid_predisposition.json": "Atypical teratoid/rhabdoid tumour, schwannoma"}
GENE_DEMO = {"examples/published/li_fraumeni.json": "TP53", "examples/published/men2a.json": "RET", "examples/published/rhabdoid_predisposition.json": "SMARCB1"}
# Colour is used only where it means something. Each pastel is a background; the text on it is the dark shade of the
# same hue (contrast above 4.5:1). The brand teal is for buttons, links and the most-likely bar only.
TONE = {"refer": ("#9F1239", "#FCE7EA"), "consider": ("#854D0E", "#FBF1C7"), "low": ("#1E4E79", "#E2EDF8"),
        "supports": ("#3730A3", "#E7E8FB"), "against": ("#9A3412", "#FCE9DC"), "missing": ("#4B5563", "#EEF0F2"),
        "record": ("#7A5417", "#F6EDDC"), "hpo": ("#6B21A8", "#F1E7FA"), "brand": ("#0B4A4C", "#E1F0EF")}
SOURCE_STYLE = {"patient record": ("Patient record", "record"), "paper": ("HPO annotation · paper", "hpo"),
                "database entry": ("HPO annotation · OMIM or Orphanet", "hpo")}
SECTIONS = {"supports": ("What fits", "supports"), "against": ("What does not fit", "against"),
            "expected_but_missing": ("Usually present, not recorded", "missing")}
DOTS = {"very strong": "●●●", "strong": "●●○", "moderate": "●○○", "weak": "○○○"}
FORM = {"case_id": "", "age": None, "sex": "unknown", "setting": "", "example": "", "note": "", "present": [],
        "absent": [], "other_terms": [], "genes": "", "family": []}

st.set_page_config(page_title="Hoofbeats Oncology · cancer predisposition", page_icon="🦓", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
:root{--ink:#1C1F26;--muted:#5B6170;--faint:#80868F;--line:#E5E6E1;--page:#FAFAF7;--card:#FFFFFF;--panel:#F1F2EE;
      --brand:#0F6466;--brand-ink:#0B4A4C;--brand-wash:#E1F0EF}
html, body, p, li, label, input, textarea, button, h1, h2, h3, h4, summary,
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"], [data-baseweb="tab"] {
  font-family:'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif !important}
.stApp{background:var(--page)}
.block-container{padding-top:1.5rem;padding-bottom:3rem;max-width:1240px}
h1{font-size:1.7rem !important;font-weight:700 !important;letter-spacing:-0.02em;color:var(--ink);padding:0.2rem 0 0.1rem 0 !important}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li{line-height:1.55}
[data-testid="stCaptionContainer"]{color:var(--muted)}
a{color:var(--brand)}
.top{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;padding:0 0 14px 0;
     margin:0 0 20px 0;border-bottom:1px solid var(--line)}
.brand{display:flex;align-items:center;gap:11px}
.mark{width:30px;height:30px;border-radius:8px;flex:none;border:1.5px solid var(--brand);
      background:repeating-linear-gradient(135deg,var(--brand) 0 4px,#FFFFFF 4px 8px)}
.brand b{display:block;font-size:1.05rem;color:var(--ink);font-weight:700;letter-spacing:-0.01em;line-height:1.25}
.brand span{display:block;font-size:0.8rem;color:var(--muted);line-height:1.3}
.steps{display:flex;gap:6px;flex-wrap:wrap}
.step{font-size:0.8rem;font-weight:500;padding:5px 12px;border-radius:999px;color:var(--muted);
      border:1px solid var(--line);background:var(--card)}
.step.on{background:var(--brand);border-color:var(--brand);color:#FFFFFF}
.step.done{background:var(--brand-wash);border-color:transparent;color:var(--brand-ink)}
[class*="st-key-card"]{background:var(--card);border-radius:12px !important;box-shadow:0 1px 2px rgba(28,31,38,0.04)}
.eyebrow{font-size:0.7rem;font-weight:600;letter-spacing:0.07em;text-transform:uppercase;color:var(--muted);margin:0 0 8px 0}
.big{font-size:1.9rem;font-weight:700;line-height:1.1;color:var(--ink);letter-spacing:-0.02em;font-variant-numeric:tabular-nums}
.name{font-size:1.08rem;font-weight:700;line-height:1.3;color:var(--ink);letter-spacing:-0.01em}
.lead{font-size:0.88rem;color:var(--ink);margin:8px 0 0 0;line-height:1.45}
.muted{color:var(--muted);font-size:0.86rem}
.small{font-size:0.8rem;color:var(--muted);line-height:1.5}
.sect{font-weight:600;color:var(--ink);font-size:1.02rem;margin:18px 0 8px 0;letter-spacing:-0.005em}
.sub{font-weight:600;color:var(--ink);font-size:0.92rem;margin:14px 0 4px 0}
.sub .muted{font-weight:400}
.tag{display:inline-block;border-radius:6px;padding:1px 8px;font-size:0.74rem;font-weight:600;margin:2px 6px 2px 0;
     line-height:1.6;white-space:nowrap}
.tier{display:inline-block;border-radius:8px;padding:3px 12px;font-size:1.25rem;font-weight:700;letter-spacing:-0.01em}
.chips{margin:2px 0 6px 0}
.chip{display:inline-block;border-radius:6px;padding:2px 9px;margin:4px 5px 0 0;font-size:0.82rem;background:var(--card);
      border:1px solid var(--line);color:var(--ink)}
.chip.no{background:#FCE9DC;border-color:transparent;color:#9A3412}
.chip.more{background:transparent;border-style:dashed;color:var(--muted)}
.chip.key{background:var(--brand-wash);border-color:transparent;color:var(--brand-ink);font-weight:600}
.meter{height:6px;background:var(--panel);border-radius:3px;overflow:hidden;margin:12px 0 4px 0}
.meter > div{height:100%;border-radius:3px}
.pt h2{font-size:1.45rem;margin:0;padding:0 !important;color:var(--ink);font-weight:700;letter-spacing:-0.02em}
.hero .row{display:flex;justify-content:space-between;align-items:flex-start;gap:16px}
.hero .hname{font-size:1.4rem;font-weight:700;color:var(--ink);line-height:1.25;letter-spacing:-0.015em;margin:2px 0 6px 0}
.hero .num{text-align:right;flex:none}
.hero .num b{display:block;font-size:2rem;line-height:1;color:var(--brand);font-variant-numeric:tabular-nums}
.hero .num span{color:var(--muted);font-size:0.74rem}
.bar{height:6px;background:var(--panel);border-radius:3px;overflow:hidden;margin:10px 0}
.bar > div{height:100%;background:var(--brand);border-radius:3px}
.ratio{color:var(--brand-ink);font-size:0.84rem;font-weight:600}
.notes{color:var(--muted);font-size:0.87rem;line-height:1.7;margin:8px 0 10px 0}
.notes b{color:var(--ink);font-weight:600}
.cmp{line-height:1.65;margin:4px 0 8px 0;font-size:0.9rem}
.rejected{opacity:0.45}
.synrow{padding:10px 0;border-bottom:1px solid var(--line);font-size:0.92rem;line-height:1.5}
.crit{padding:12px 0;border-bottom:1px solid var(--line);font-size:0.92rem;line-height:1.5}
.crit ul{margin:4px 0 0 0;padding-left:20px}
.how{color:var(--muted);font-size:0.84rem;line-height:1.6;margin:14px 0 0 0}
.doc{font-family:ui-monospace,Menlo,monospace;font-size:0.84rem;line-height:1.65;white-space:pre-wrap;
     background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;color:var(--ink)}
.doc mark{background:#FBF1C7;color:var(--ink);padding:0 2px;border-radius:3px;outline:2px solid #D9B44A}
.disclaimer{color:var(--faint);font-size:0.78rem;line-height:1.5;margin:32px 0 0 0;padding-top:12px;border-top:1px solid var(--line)}
[data-testid='stAppDeployButton']{display:none}
[data-baseweb="tab-list"]{gap:6px}
[data-baseweb="tab"]{font-weight:500}
[data-testid="stExpander"] details{background:var(--card);border-radius:10px}
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button, .stLinkButton a{border-radius:8px}
[data-testid='stPopoverButton'] > div{width:100%;display:flex;justify-content:space-between;align-items:center;gap:8px;text-align:left}
[data-testid='stPopoverButton'] > div > div:first-child{flex:1;display:flex;justify-content:flex-start}
[data-testid='stPopoverButton'] [data-testid='stMarkdownContainer'] p{text-align:left}
</style>""", unsafe_allow_html=True)

ss = st.session_state
ss.setdefault("page", "patient")
ss.setdefault("form", dict(FORM))
ss.setdefault("actions", {})
for _k, _v in FORM.items():
    ss.form.setdefault(_k, _v)


@st.cache_resource(show_spinner="Loading HPO and Phenopacket Store (the first start downloads about 70 MB)...")
def engine() -> Engine:
    download(DATA, missing_only=True, log=lambda *a: None)
    return Engine(DATA / "kb", DATA / "phenopacket-store", log=lambda *a: None)


@st.cache_resource(show_spinner=False)
def note_reader():
    try:
        from onco.reader import extractor
        extractor(str(DATA / "kb" / "hp.obo"))
        return True
    except (SystemExit, Exception):
        return False


@st.cache_data(show_spinner=False)
def hpo_terms(_release: str) -> dict:
    ont = engine().ont
    return {ont.name(t): t for t in sorted(ont.descendants("HP:0000118"))
            if t in ont.terms and not ont.terms[t].obsolete and t != "HP:0000118"}


@st.cache_data(show_spinner=False)
def gene_names(_release: str) -> list[str]:
    return sorted(engine().r.db.gene_diseases)


@st.cache_data(show_spinner=False)
def evaluation() -> dict:
    return load_json(ROOT / "results/evaluation.json", {})


def pct(p):
    return "<1%" if 0 < p < 0.005 else f"{p:.0%}"


def go(page):
    ss.page = page
    st.rerun()


def load_json(p, default):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


def number(s):
    m = re.match(r"[\d.]+", str(s))
    return float(m.group()) if m else None


def fill_form(c, example=""):
    f = ss.form
    by_id = {v: k for k, v in hpo_terms(HPO_RELEASE).items()}
    terms = c.get("hpo_terms", [])
    pick = lambda st_: [by_id[t["id"]] for t in terms if t.get("status", "present") == st_ and t["id"] in by_id]
    f.update(dict(FORM), example=example, case_id=c.get("case_id", ""), age=c.get("age"), sex=c.get("sex") or "unknown",
             note=c.get("note_text", ""), genes=", ".join(c.get("genes", [])), present=pick("present"), absent=pick("absent"),
             other_terms=[t for t in terms if t.get("status", "present") not in ("present", "absent") or t["id"] not in by_id],
             family=[dict(x) for x in c.get("family_history", [])])


@st.cache_data(show_spinner="Reading the findings and ranking the diseases...", max_entries=64)
def analyse(spec_json: str) -> dict:
    spec, e = json.loads(spec_json), engine()
    present, absent, family, quotes, read = list(spec["present"]), list(spec["absent"]), list(spec["family_terms"]), {}, False
    if spec["note"].strip() and note_reader():
        from onco.reader import case_from_text
        got = case_from_text(spec["note"], obo=str(DATA / "kb" / "hp.obo"))
        present += got.present
        absent += got.absent
        family += [t for x in got.meta["relatives"] if not x["relative"] for t in x["terms"]]
        quotes, read = got.meta["quotes"], True
    named = [] if spec["family"] else relatives_from_text(spec["note"])
    for x in spec.get("tests", []):
        if x["result"] == "positive":
            present += x["terms"][:1]
        else:
            absent += [t for t in x["terms"] if t not in present]
    drop = set(spec["dropped"])
    keep = lambda xs: [t for t in dict.fromkeys(xs) if t not in drop]
    prof = {"id": spec["case_id"], "age": str(spec["age"] or ""), "sex": spec["sex"], "present": keep(present),
            "absent": [t for t in keep(absent) if t not in present], "genes": spec["genes"], "truth": spec["truth"],
            "papers": spec["papers"], "family_history": spec["family"], "notes": spec["note"]}
    c = from_profile({k: v for k, v in prof.items() if v not in ("", None)}, e.ont, spec["case_id"])
    c.meta["relatives"] = c.meta["relatives"] + named
    fam = [] if named else keep(family)
    if fam:
        c.meta["relatives"] = c.meta["relatives"] + [{"relative": "", "degree": None, "sibling": False, "terms": fam, "age": None}]
        c.meta["family_findings"] = [e.ont.name(t) for t in fam]
    a = e.assess(c)
    a["tests_entered"] = spec.get("tests", [])
    a["read"] = {"note_read": read, "reader": note_reader(), "quotes": quotes, "dropped": sorted(drop), "named": named,
                 "family_terms": [{"id": t, "term": e.ont.name(t)} for t in fam]}
    a["summary"] = summary(a)
    return a


def spec_from_form(dropped=(), genes=None):
    f, names = ss.form, hpo_terms(HPO_RELEASE)
    ex = load_json(ROOT / f["example"], {}) if f["example"] else {}
    return {"case_id": f["case_id"], "age": f["age"], "sex": f["sex"] if f["sex"] in ("female", "male") else "",
            "note": f["note"], "present": [names[n] for n in f["present"]], "absent": [names[n] for n in f["absent"]],
            "family_terms": [t["id"] for t in f["other_terms"] if t.get("status") == "family"],
            "genes": genes if genes is not None else [g.strip().upper() for g in f["genes"].split(",") if g.strip()],
            "family": [{"relative": r.get("relative") or "", "cancer": r["cancer"], "age": r.get("age")} for r in f["family"]],
            "truth": ex.get("truth", []), "papers": ex.get("source_pmids", []), "dropped": sorted(dropped)}


def run(spec):
    try:
        ss.assessment = analyse(json.dumps(spec, sort_keys=True))
        ss.spec = spec
        ss.stale = False
        return True
    except SystemExit as e:
        st.error(f"Could not read the findings: {e}")
    except Exception:
        ss.stale = True
        st.error("Something went wrong while analysing this record, so the diagnosis was not updated. "
                 "Check the findings and try again.")
        if os.environ.get("HOOFBEATS_DEBUG") == "1":
            raise
    return False



def tag(label, tone, cls="tag"):
    fg, bg = TONE[tone]
    return f"<span class='{cls}' style='color:{fg};background:{bg}'>{html.escape(label)}</span>"


def card(key):
    try:
        return st.container(border=True, key=f"card-{key}")
    except TypeError:
        return st.container(border=True)


def disclaimer():
    st.markdown("<div class='disclaimer'>Decision support only: Hoofbeats Oncology helps you review a case; it does not "
                "replace clinical judgement and gives no treatment advice. Validated on published case reports, not on "
                "clinic patients. Nothing entered here is stored after the browser session ends.</div>",
                unsafe_allow_html=True)


def stepper(active):
    if PUBLIC_DEMO:
        st.warning("Public demo. Do not enter real patient information: anything typed here is processed on a "
                   "shared cloud server. Use the examples or published cases.")
    order = ["patient", "clinical", "results"]
    labels = ["Patient", "Findings", "Diagnosis"]
    steps = ""
    if active in order:
        idx = order.index(active)
        steps = "<div class='steps'>" + "".join(
            f"<span class='step {'on' if i == idx else 'done' if i < idx else ''}'>{'✓ ' if i < idx else f'{i + 1} · '}{b}</span>"
            for i, b in enumerate(labels)) + "</div>"
    st.markdown("<div class='top'><div class='brand'><span class='mark'></span><div><b>Hoofbeats Oncology</b>"
                "<span>Cancer predisposition screening with every explanation checked against its evidence</span></div>"
                f"</div>{steps}</div>", unsafe_allow_html=True)


def page_patient():
    stepper("patient")
    st.title("Start a case")
    st.markdown("<p class='muted' style='max-width:780px;font-size:0.95rem'>Enter who the patient is and what you found. "
                "Hoofbeats Oncology checks for a cancer predisposition syndrome, says whether to refer for germline "
                "testing, lists the likely diseases with the evidence for each, and suggests the genes to test.</p>",
                unsafe_allow_html=True)
    f = ss.form
    left, right = st.columns([3, 2], gap="large")
    with left:
        st.markdown("<div class='sect' style='margin-top:6px'>Try a published patient</div>", unsafe_allow_html=True)
        cols = []
        for i, (ex, label) in enumerate(ONCOLOGY_EXAMPLES.items()):
            c = load_json(ROOT / ex, {})
            who = " ".join(x for x in (f"{c['age']}-year-old" if c.get("age") else "", c.get("sex") or "") if x)
            kind = tag("Case text", "record") if c.get("note_text") else tag("Curated findings", "hpo")
            if i % 2 == 0:
                cols = st.columns(2)
            with cols[i % 2]:
                with card(f"ex{i}"):
                    st.markdown(kind + (f"<span class='small'>{html.escape(who)}</span>" if who else ""),
                                unsafe_allow_html=True)
                    if st.button(label, key=f"ex-{ex}", width="stretch"):
                        fill_form(c, example=ex)
                        go("clinical")
        st.caption("De-identified patients from published case reports. Case text is read from the report itself; "
                   "curated findings come from Phenopacket Store. Syndrome names and gene symbols are masked, and each "
                   "patient's own paper is removed from the knowledge base before scoring, so the system cannot "
                   "recognise the paper instead of the patient.")
        if st.button("How well does the cancer predisposition check work?"):
            ss.back_to = "patient"
            go("validation")
    with right:
        st.markdown("<div class='sect' style='margin-top:6px'>Or enter a new patient</div>", unsafe_allow_html=True)
        with card("new"):
            with st.form("patient", border=False):
                case_id = st.text_input("Patient ID (no names)", value=f["case_id"], placeholder="e.g. clinic-0042")
                c2, c3 = st.columns(2)
                age = c2.number_input("Age (years)", min_value=0, max_value=120,
                                      value=int(f["age"]) if f["age"] is not None else None, placeholder="e.g. 17")
                sexes = ["unknown", "female", "male", "other"]
                sex = c3.selectbox("Sex", sexes, index=sexes.index(f["sex"]) if f["sex"] in sexes else 0)
                setting = st.text_input("Clinic or setting (optional)", value=f["setting"],
                                        placeholder="e.g. cancer genetics clinic")
                if st.form_submit_button("Next: enter the findings", type="primary", width="stretch"):
                    if not case_id.strip():
                        st.error("Please enter a patient ID.")
                    else:
                        f.update(case_id=re.sub(r"[^A-Za-z0-9_-]+", "-", case_id.strip()), age=age, sex=sex,
                                 setting=setting, example="" if case_id.strip() != f["case_id"] else f["example"])
                        go("clinical")
    disclaimer()


def page_clinical():
    stepper("clinical")
    f = ss.form
    who = " ".join(x for x in (f"{f['age']}-year-old" if f["age"] is not None else "", f["sex"] if f["sex"] != "unknown" else "") if x)
    st.title("Findings")
    st.caption(f"Patient {f['case_id'] or 'unnamed'}" + (f" · {who}" if who else "") + (f" · {f['setting']}" if f["setting"] else ""))
    names = hpo_terms(HPO_RELEASE)

    left, right = st.columns([3, 2], gap="large")
    with left:
        with card("note"):
            st.markdown("<div class='sub' style='margin-top:0'>Clinical note</div><div class='small'>Write as you "
                        "normally would. You can check and correct what was read on the next page.</div>",
                        unsafe_allow_html=True)
            note = st.text_area("Clinical note", value=f["note"], height=320, label_visibility="collapsed",
                                placeholder="History, examination, pathology and anything else, in your own words. "
                                            "Negations such as 'no café-au-lait macules' are understood.")
            if not note_reader():
                st.caption("On this server the note is read for tumour results (MMR, SDHB, INI1, BRG1, DICER1) only; "
                           "pick the findings on the right. Findings are read from the note when the main hoofbeats "
                           "repo is installed next to this one.")
    with right:
        with card("terms"):
            st.markdown("<div class='sub' style='margin-top:0'>Structured findings</div><div class='small'>Optional "
                        "when the note says it all.</div>", unsafe_allow_html=True)
            present = st.multiselect("Symptoms, signs or tumours present", list(names), default=f["present"],
                                     placeholder="Type to search")
            absent = st.multiselect("Checked and absent", list(names), default=f["absent"], placeholder="Type to search")
            if f["other_terms"]:
                st.caption(f"Also kept from the example: {len(f['other_terms'])} finding(s) marked as family history "
                           "or uncertain.")
            genes = st.text_input("Known germline gene results (pathogenic variants)", value=f["genes"],
                                  placeholder="e.g. TP53 (optional)")

    with st.expander("Family history of cancer (optional)" + (" · entered" if f["family"] else ""),
                     expanded=bool(f["family"])):
        family = st.data_editor(f["family"] or [{"relative": None, "cancer": None, "age": None}],
                                num_rows="dynamic", width="stretch", key="family_editor",
                                column_config={"relative": st.column_config.SelectboxColumn("Relative", options=RELATIVES),
                                               "cancer": st.column_config.TextColumn("Cancer", help="e.g. breast cancer, osteosarcoma"),
                                               "age": st.column_config.NumberColumn("Age at diagnosis", min_value=0, max_value=120)})
        st.caption("Checked against the Chompret, Amsterdam II-style and NCCN-style criteria; meeting one raises the "
                   "referral to Refer. Relatives' cancers also count in the disease ranking, weighted by how closely "
                   "related they are. Relatives named in the note are read from it when this table is empty.")

    b2, b1, _gap = st.columns([1.3, 0.6, 5])
    submit = b2.button("Find likely diagnoses", type="primary", width="stretch")
    back = b1.button("Back", width="stretch")
    rows = [{k: x for k, x in r.items() if x not in (None, "")} for r in family if r.get("cancer")]
    if back:
        f.update(note=note, present=present, absent=absent, genes=genes, family=rows)
        go("patient")
    if submit:
        if not (note.strip() or present or absent):
            st.error("Please enter a note or some findings.")
            return
        both = sorted(set(present) & set(absent))
        if both:
            st.error("Marked both present and absent: " + ", ".join(both) + ". Keep each finding in one list.")
            return
        f.update(note=note, present=present, absent=absent, genes=genes, family=rows,
                 case_id=f["case_id"] or time.strftime("patient-%H%M%S"))
        ss.gene_demo = None
        if run(spec_from_form()):
            if not ss.assessment["present"]:
                st.error("No findings were recognised. Pick them from the lists on the right.")
                return
            go("results")
    disclaimer()


def plain(sentence):
    s = re.sub(r"\s*\[[^\]]*\b[PK]\d+\b[^\]]*\]?\s*$", "", sentence).strip()
    s = re.sub(r"\.?\s*LR [\d.]+\.?$", ".", s)
    s = re.sub(r"^Has '([^']+)';", r"The patient has \1;", s)
    s = re.sub(r"^Lacks '([^']+)',", r"The patient does not have \1,", s)
    return s.rstrip(".") + "."


def source_chips(sources):
    out = []
    for s in sources:
        lbl, tone = SOURCE_STYLE.get(s, (s, "missing"))
        out.append(tag(lbl, tone))
    return "".join(out)


def literature_link(ref, finding):
    pmid = ref.split(":")[-1]
    frag = f"#:~:text={urlquote(finding)}" if finding else ""
    return f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/{frag}"


def ref_link(ref, finding):
    if ref.startswith("PMID"):
        return f"📚 Open {ref} on PubMed", literature_link(ref, finding)
    if ref.startswith("OMIM"):
        return f"📚 Open {ref}", f"https://omim.org/entry/{ref.split(':')[-1]}"
    if ref.startswith("ORPHA"):
        return f"📚 Open {ref}", f"https://www.orpha.net/en/disease/detail/{ref.split(':')[-1]}"
    return None


def fit(x):
    t = x["text"]
    name = re.search(r"'([^']+)'", t)
    via = re.search(r"shows '([^']+)', the broader", t)
    freq = re.search(r"~(\d+)%", t)
    lr = re.search(r"LR (\d+(?:\.\d+)?)", t)
    lr = float(lr.group(1)) if lr else 1.0
    strength = "very strong" if lr >= 100 else "strong" if lr >= 10 else "moderate" if lr >= 3 else "weak"
    return {"finding": name.group(1) if name else plain(t), "via": via.group(1) if via else None,
            "freq": int(freq.group(1)) if freq else None, "strength": strength, "item": x}


def evidence_links(x, key, quotes):
    finding = fit(x)["finding"]
    for k, ev in enumerate(x.get("evidence", [])):
        if ev["id"].startswith("P"):
            st.markdown(tag("Patient record", "record") + html.escape(plain(ev["text"])), unsafe_allow_html=True)
            hit = re.search(r"'([^']+)'", ev["text"])
            q = next((v for kk, v in quotes.items() if hit and kk.endswith(("|present", "|absent"))
                      and engine().ont.name(kk.split("|")[0]) == hit.group(1)), None)
            if q:
                if st.button(f"📄 Clinical note: “{q[:60]}”", key=f"{key}-q{k}", width="stretch"):
                    ss.evidence = {"quote": q, "title": hit.group(1)}
                    go("evidence")
            else:
                st.caption("Entered directly as a finding.")
        else:
            st.markdown(tag("HPO annotation", "hpo") + html.escape(plain(ev["text"]))
                        + "<div class='small'>Disease features curated from the papers listed.</div>",
                        unsafe_allow_html=True)
            for ref in ev.get("refs", [])[:4]:
                link = ref_link(ref, finding)
                if link:
                    st.link_button(link[0], link[1], width="stretch")


# One set of words for the referral level, everywhere: Refer, Consider review, Low.
TIERS = {"criteria": ("Refer", "refer", "A testing guideline or criterion is met; each one names its source."),
         "pattern": ("Consider review", "consider",
                     "No guideline criterion is met, but the findings point to a cancer predisposition syndrome."),
         "low": ("Low", "low", "No criterion is met and the findings do not point to a syndrome. This does not rule one out.")}
ONC_LEVEL = {"suggested": ("Refer", "refer"), "raised": ("Refer", "refer"), "low": ("Low", "low")}


def level_note(level):
    flag = dict(evaluation().get("held flag", []))
    sens, spec = number(flag.get("sensitivity, CPS patients")), number(flag.get("specificity, other tumour patients"))
    if sens is None or spec is None:
        return "Run python -m onco evaluate to measure this level."
    if level == "low":
        return (f"About {100 - sens:.0f}% of syndrome patients scored this low on held-out published patients, so it "
                "makes a syndrome less likely but does not rule it out.")
    if level == "raised":
        return "Raised by the family history or a tumour result; these rules were not part of the held-out test."
    return (f"On held-out published patients, {sens:.0f}% of syndrome patients reach this level, and "
            f"{100 - spec:.0f}% of tumour patients without one.")


def tier_of(fl):
    if fl.get("tier") in TIERS:
        label, tone, note = TIERS[fl["tier"]]
        return label, tone, note
    level = "suggested" if fl["share"] >= fl["threshold"] else "raised" if fl["refer"] else "low"
    label, tone = ONC_LEVEL[level]
    return label, tone, level_note(level)


def criteria_met(fl):
    met = [x["rule"] for x in (fl.get("rules") or []) + (fl.get("patient_rules") or []) + (fl.get("tumour_rules") or [])]
    met += [f"{m['marker'].capitalize()} (tumour result)" for m in fl.get("markers") or []]
    pm = fl.get("premm5")
    if pm and pm.get("lynch_cancer") and pm.get("test"):
        met.append(f"PREMM5 {pm['probability']:.1%}")
    return met


def syndrome_row(x, k):
    spec = ", ".join(("<b>" + html.escape(t["term"]) + "</b>") if t["present"] else
                     ("<s>" + html.escape(t["term"]) + "</s>") if t["absent"] else html.escape(t["term"])
                     for t in x["spectrum"][:k])
    title = x.get("label") or x["name"]
    members = x.get("members") or [{"name": x["name"], "rank": x["rank"]}]
    more = x.get("n_members", len(members)) - len(members)
    entries = "; ".join(f"{html.escape(m['name'])} (#{m['rank']})" for m in members) + (f"; {more} more" if more > 0 else "")
    return (f"<b>{html.escape(title)}</b> <span class='muted'>#{x['rank']} in the full list · "
            f"{html.escape(', '.join(x['genes']) or 'no gene')}</span><br>"
            f"<span class='small'>{entries}</span><br>"
            f"<span class='small'>{spec or 'no tumour types annotated'}</span>")


def decision_row(a):
    """The answer first: referral level, leading syndrome, testing yield and genes, in four cards."""
    fl = a["flag"]
    label, tone, note = tier_of(fl)
    met = criteria_met(fl)
    fg, _bg = TONE[tone]
    c1, c2, c3, c4 = st.columns([1.15, 1.15, 0.85, 1.25])
    with c1, card("tier"):
        reason = ("Met: " + "; ".join(html.escape(m) for m in met[:3]) + (f"; {len(met) - 3} more" if len(met) > 3 else "")
                  if met else html.escape(note))
        st.markdown(f"<div class='eyebrow'>Germline referral</div>{tag(label, tone, 'tier')}"
                    f"<div class='lead'>{reason}</div>"
                    f"<div class='meter'><div style='width:{max(1, fl['share'] * 100):.0f}%;background:{fg}'></div></div>"
                    f"<div class='small'><b>{fl['share']:.0%}</b> of the probability is on cancer predisposition "
                    "syndromes</div>", unsafe_allow_html=True)
    with c2, card("lead"):
        top = (a.get("syndromes") or [None])[0]
        if top:
            st.markdown("<div class='eyebrow'>Leading syndrome</div>"
                        f"<div class='name'>{html.escape(top.get('label') or top['name'])}</div>"
                        f"<div class='lead'>#{top['rank']} of {a['n_diseases']:,} diseases · "
                        f"{html.escape(', '.join(top['genes'][:4]) or 'no gene')}</div>"
                        + (f"<div class='small' style='margin-top:6px'>Next: {html.escape(a['syndromes'][1].get('label') or a['syndromes'][1]['name'])} "
                           f"(#{a['syndromes'][1]['rank']})</div>" if len(a["syndromes"]) > 1 else ""),
                        unsafe_allow_html=True)
        else:
            st.markdown("<div class='eyebrow'>Leading syndrome</div><div class='muted'>No cancer predisposition "
                        "syndrome ranks near the top.</div>", unsafe_allow_html=True)
    with c3, card("yield"):
        y = fl.get("yield")
        st.markdown("<div class='eyebrow'>Testing yield</div>"
                    + (f"<div class='big'>{y['yield']:.0%}</div><div class='small' style='margin-top:6px'>Expected chance "
                       f"a germline panel finds a pathogenic variant (baseline {y['prior']:.0%})</div>" if y else
                       "<div class='big'>–</div><div class='small'>Not estimated without a tumour.</div>"),
                    unsafe_allow_html=True)
    with c4, card("genes"):
        lead = set(g for s in (a.get("syndromes") or [])[:1] for g in s["genes"]) | set(a["genes"])
        order = sorted(a["panel"], key=lambda g: (g not in lead, g))
        st.markdown("<div class='eyebrow'>Germline genes to consider</div>"
                    + ("<div class='chips'>" + "".join(
                        f"<span class='chip{' key' if g in lead else ''}'>{html.escape(g)}</span>" for g in order) + "</div>"
                       if order else "<span class='muted'>none</span>")
                    + "<div class='small'>From the leading syndrome families and the criteria met; the leading "
                      "family's genes are highlighted.</div>", unsafe_allow_html=True)
        if a.get("after_gene"):
            st.markdown(f"<div class='sub'>With the reported gene ({html.escape(', '.join(a['genes']))})</div>"
                        "<ol style='margin:0;padding-left:20px;font-size:0.88rem'>"
                        + "".join(f"<li>{html.escape(x['name'])}</li>" for x in a["after_gene"]) + "</ol>",
                        unsafe_allow_html=True)


def criteria_tab(a):
    """Every guideline, criterion and piece of risk evidence behind the referral level, each with its source."""
    fl = a["flag"]
    label, tone, note = tier_of(fl)
    tumours = [t["term"] for t in a["present"] if t["tumour"]]
    st.markdown(f"<div class='crit' style='padding-top:4px'>{tag(label, tone)}<span class='muted'>{html.escape(note)} "
                f"{fl['share']:.0%} of the ranker's probability is on cancer predisposition syndromes ("
                + (f"consider review from {fl['tier_threshold']:.0%} when no criterion is met" if "tier" in fl
                   else f"referral threshold {fl['threshold']:.1%}") + ")"
                + (f"; tumours read: {html.escape(', '.join(tumours))}" if tumours else "; no tumour read")
                + ".</span></div>", unsafe_allow_html=True)

    def block(title, body, met=False):
        st.markdown(f"<div class='crit'><div class='sub' style='margin-top:0'>{tag('Met', 'refer') if met else ''}"
                    f"{title}</div>{body}</div>", unsafe_allow_html=True)

    rules = fl.get("rules") or []
    if rules:
        block("Family history criteria", "<ul>" + "".join(
            f"<li><b>{html.escape(x['rule'])}</b>: {html.escape(x['reason'])} "
            f"<span class='muted'>({html.escape(', '.join(x['genes']))})</span></li>" for x in rules)
            + "</ul><div class='small'>Approximations without a pedigree (generations and sides of the family are not "
              "checked). Meeting one raises the level to Refer.</div>", met=True)
    whole = fl.get("patient_rules") or []
    if whole:
        block("Whole-patient criteria", "<ul>" + "".join(
            f"<li><b>{html.escape(x['rule'])}</b>: {html.escape(x['reason'])} "
            + (f"<span class='muted'>({html.escape(', '.join(x['genes']))})</span>" if x["genes"] else "")
            + f"<br><span class='small'><i>{html.escape(x['source'])}</i></span></li>" for x in whole)
            + "</ul><div class='small'>Each criterion raises the level to Refer.</div>", met=True)
    alone = fl.get("tumour_rules") or []
    if alone:
        block("The patient's tumours meet a testing guideline", "<ul>" + "".join(
            f"<li><b>{html.escape(x['rule'])}</b>: {html.escape(x['reason'])} "
            f"<span class='muted'>({html.escape(', '.join(x['genes']))})</span><br>"
            f"<span class='small'><i>{html.escape(x['source'])}</i></span></li>" for x in alone)
            + "</ul><div class='small'>Guidelines recommend germline testing for every patient with these tumours, "
              "whatever the family history. Age limits use the age on the record as the age at diagnosis. The Revised "
              "Bethesda criteria call for tumour MSI or mismatch-repair testing first. Meeting one raises the level to "
              "Refer.</div>", met=True)
    marks = fl.get("markers") or []
    if marks:
        block("Tumour results that point to a germline cause", "<ul>" + "".join(
            f"<li><b>{html.escape(m['marker'].capitalize())}</b> <span class='muted'>({html.escape(', '.join(m['families']))}; "
            f"about {m['p']:.0%} of such tumours are germline)</span><br><span class='small'>“{html.escape(m['evidence'])}”<br>"
            f"{html.escape(m.get('basis', ''))} <i>{html.escape(m.get('source', ''))}</i></span></li>" for m in marks)
            + "</ul><div class='small'>Read from the note and weighted by tumour type; results in tumour types without a "
              "cited germline fraction are not used. A tumour result raises the level to Refer; for MLH1 loss, MLH1 "
              "promoter methylation or BRAF testing usually comes first.</div>", met=True)
    pm = fl.get("premm5")
    if pm and pm["lynch_cancer"]:
        block(f"PREMM5 for Lynch syndrome: {pm['probability']:.1%}",
              "<div class='small'>Chance of a pathogenic variant in MLH1, MSH2/EPCAM, MSH6 or PMS2 from age, sex and the "
              "patient's and relatives' cancers (Kastrinos et al., J Clin Oncol 2017). Testing is supported from 2.5%. "
              "The record's age is taken as the age at diagnosis.</div>", met=bool(pm["test"]))
    y = fl.get("yield")
    if y:
        top = sorted(y["by_gene"].items(), key=lambda kv: -kv[1])[:3]
        block(f"Expected germline testing yield: {y['yield']:.0%}",
              f"<div class='small'>The chance a germline panel finds a pathogenic variant, starting from {y['prior']:.0%} "
              f"in unselected patients with cancer; driven by {html.escape(y['driver'])}"
              + (" (largest contributions: " + ", ".join(f"{g} {v:.1%}" for g, v in top if v >= 0.005) + ")"
                 if any(v >= 0.005 for _, v in top) else "")
              + ". Estimated from published cohorts, not calibrated on clinic patients.</div>")
    ev = [x for x in fl.get("age_evidence") or [] if x["lr"] >= 1.5 or x["lr"] <= 0.67]
    if ev:
        block("Tumour type and age against published carrier risks", "<div class='small'>" + "; ".join(
            f"<b>{html.escape(x['gene'])}</b>: {html.escape(x['tumour'].lower())} "
            f"{'more' if x['lr'] > 1 else 'less'} likely in carriers ({x['lr']:.1f}x)" for x in ev[:6])
            + ". Among cancer patients of the same age, from carrier cohorts (Li-Fraumeni: Mai 2016; Lynch: Prospective "
              "Lynch Syndrome Database; BRCA1/2: Antoniou 2003) and SEER. These add to the ranking of the matching "
              "syndromes.</div>")
    ped = [x for x in fl.get("pedigree_evidence") or [] if x["lr"] >= 1.5]
    if ped:
        block("Family history under dominant inheritance", "<div class='small'>How much more likely the relatives' "
              "cancers are if the patient carries each gene: "
              + "; ".join(f"<b>{html.escape(x['gene'])}</b> {x['lr']:.1f}x" for x in ped[:6])
              + ". Each relative's cancers are weighed by age, by the same tables, and by the chance that relative shares "
                "the variant; relatives on one side of the family support the variant coming from that side. Ages not "
                "given are taken as 50. This adds to the ranking of the matching syndromes.</div>")
    rel = [x for x in a.get("relatives") or [] if x["relative"]]
    if rel:
        block("Relatives' cancers counted in the ranking", "<div class='small'>" + "; ".join(
            f"{html.escape(x['relative'])}: {html.escape(', '.join(x['terms']) or 'not recognised')}"
            + (f" at {x['age']:g}" if x["age"] is not None else "") for x in rel) + "</div>")
    elif tumours and not a["read"]["family_terms"]:
        st.caption("Add the family history on the findings page to check the Chompret, Amsterdam II-style and "
                   "NCCN-style criteria.")
    if a["read"]["family_terms"]:
        st.caption("Family history read from the note, counted as one relative of unknown degree: "
                   + ", ".join(x["term"] for x in a["read"]["family_terms"]) + ".")
    st.caption("Validated on published case reports, not on clinic patients. Decision support only.")
    if st.button("See the evidence and the weak spots", key="to-validation"):
        ss.back_to = "results"
        go("validation")


def syndromes_tab(a):
    st.markdown("<div class='sect' style='margin-top:4px'>Leading syndrome families</div>", unsafe_allow_html=True)
    for n, x in enumerate(a["syndromes"], 1):
        st.markdown(f"<div class='synrow'>{n}. {syndrome_row(x, 5)}</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='sect'>All {a['n_syndromes']} cancer predisposition syndromes, ranked</div>"
                "<div class='small'>The same ranking, keeping only the cancer predisposition syndromes and grouping "
                "their catalogue entries into syndrome families.</div>", unsafe_allow_html=True)
    for n, x in enumerate(a["syndromes_only"], 1):
        st.markdown(f"<div class='synrow'>{n}. {syndrome_row(x, 4)}</div>", unsafe_allow_html=True)
    st.markdown("<div class='how'>Tumour types annotated in HPO, not lifetime risks: <b>bold</b> = present in this "
                "patient, <s>struck</s> = recorded absent.</div>", unsafe_allow_html=True)


def gene_demo(a):
    gene = GENE_DEMO.get(ss.form.get("example"))
    shown = ss.get("gene_demo")
    if shown and a.get("after_gene"):
        with card("genedemo"):
            st.markdown(f"<div class='sub' style='margin-top:0'>Before and after: {html.escape(shown['gene'])}: "
                        "pathogenic variant</div>", unsafe_allow_html=True)
            b, c = st.columns(2)
            b.markdown("<div class='small'>Findings only</div><ol style='margin:4px 0 0 0;padding-left:20px'>" + "".join(
                f"<li>{html.escape(x['name'])}</li>" for x in shown["before"]) + "</ol>", unsafe_allow_html=True)
            c.markdown(f"<div class='small'>With {html.escape(shown['gene'])}: pathogenic</div>"
                       "<ol style='margin:4px 0 0 0;padding-left:20px'>" + "".join(
                           f"<li>{html.escape(x['name'])}"
                           + (f" <span class='muted'>· was #{shown['ranks'][x['id']]}</span>"
                              if shown["ranks"].get(x["id"]) not in (None, i)
                              else " <span class='muted'>· new</span>" if x["id"] not in shown["ranks"] else "")
                           + "</li>" for i, x in enumerate(a["after_gene"], 1)) + "</ol>", unsafe_allow_html=True)
            st.caption("A pathogenic variant supports a diagnosis but does not confirm it on its own: check the report "
                       "against the findings. Clear the gene result in Next steps to go back.")
        return
    if not gene or a["genes"]:
        return
    with card("genedemo"):
        c1, c2 = st.columns([3, 1], vertical_alignment="center")
        c1.markdown(f"**Try the gene result.** The paper reports a pathogenic {gene} variant in this patient. Add it to "
                    "see how the list changes.")
        if c2.button(f"Add {gene}: pathogenic", type="primary", width="stretch"):
            before = a["combined"][:5]
            ss.gene_demo = {"gene": gene, "before": [{"id": x["id"], "name": x["name"]} for x in before],
                            "ranks": {x["id"]: i for i, x in enumerate(a["combined"], 1)}}
            for s in a["syndromes"] + a["syndromes_only"]:
                for m in s["members"]:
                    ss.gene_demo["ranks"].setdefault(m["id"], m["rank"])
            if run(dict(ss.spec, genes=[gene])):
                st.rerun()


def page_results():
    stepper("results")
    a, spec = ss.get("assessment"), ss.get("spec")
    if not a:
        st.info("No results yet.")
        if st.button("Start"):
            go("patient")
        return
    key = a["case"]
    actions = ss.actions.setdefault(key, {"picked": None, "rejected": []})
    quotes = a["read"]["quotes"]
    sex = a["meta"].get("sex")
    who = ", ".join(x for x in (f"{a['meta']['age']}-year-old" if a["meta"].get("age") else "", sex or "") if x)
    who = who.replace("-year-old, ", "-year-old ")
    present, absent = a["present"], a["absent"]
    by_id = {t["id"]: t for t in present}

    src = (load_json(ROOT / ss.form["example"], {}).get("source") or {}) if ss.form.get("example") else {}
    cite = (f" · published patient, <a href='https://pubmed.ncbi.nlm.nih.gov/{html.escape(src['pmid'])}/' target='_blank'>"
            f"PMID {html.escape(src['pmid'])}</a> ({html.escape(src.get('dataset', ''))})") if src.get("pmid") else ""
    if src.get("licence"):
        cite += (f" · case text from PubMed Central open access ({html.escape(src['licence'])})"
                 + (", syndrome names and gene symbols masked" if src.get("masked") else ""))
    h1, h3 = st.columns([6, 1], vertical_alignment="center")
    h1.markdown(f"<div class='pt'><h2>{html.escape(who.capitalize() or 'Patient')}</h2>"
                f"<div class='muted' style='margin-top:2px'>Patient {html.escape(key)} · {len(present)} finding"
                f"{'' if len(present) == 1 else 's'} present, {len(absent)} checked and absent{cite}</div></div>",
                unsafe_allow_html=True)
    if h3.button("Edit findings", width="stretch"):
        go("clinical")
    shown_chips = present[:10]
    chips = "".join(f"<span class='chip'>{html.escape(t['term'])}</span>" for t in shown_chips) + \
        "".join(f"<span class='chip no'>no {html.escape(t['term'].lower())}</span>" for t in absent[:4])
    more = len(present) - len(shown_chips) + max(0, len(absent) - 4)
    if more:
        chips += f"<span class='chip more'>{more} more</span>"
    st.markdown(f"<div class='chips' style='margin-bottom:14px'>{chips}</div>", unsafe_allow_html=True)
    if ss.get("stale"):
        st.warning("The last update failed, so these results are from before it. Fix the problem and run it again.")
    if spec and spec["note"].strip() and not a["read"]["note_read"]:
        st.caption("The note was read for tumour results only; findings come from the lists on the findings page.")
    if len(present) < 3:
        st.warning(f"Insufficient evidence: only {len(present)} finding{'' if len(present) == 1 else 's'} present. "
                   "The list below is a weak starting point, not a differential; add more findings.")
    decision_row(a)

    def short(name, n=48):
        return name if len(name) <= n else name[:n - 1].rstrip(" ,") + "…"

    def status(d):
        if actions["picked"] == d["id"]:
            return tag("Your pick", "brand")
        if d["id"] in actions["rejected"]:
            return tag("Ruled out", "missing")
        if d["id"] in {t["id"] for t in a["truth"]}:
            return tag("Diagnosis reported in the paper", "supports")
        return ""

    def details(d, nxt=None, first=False):
        g = d.get("grounded") or {}
        picked, rejected = actions["picked"] == d["id"], d["id"] in actions["rejected"]
        if rejected:
            if st.button("Undo rule-out", key=f"undo-{d['id']}"):
                actions["rejected"].remove(d["id"])
                st.rerun()
            return
        n_kept = sum(len(v) for v in g.values())
        ground = tag(f"✓ {n_kept} statement{'' if n_kept == 1 else 's'} checked against the evidence"
                     + (f", {len(d['removed'])} hidden" if d["removed"] else ""), "brand")
        ratio = (f"<span class='ratio'>{d['probability'] / nxt:.1f}× as likely as the next disease</span>"
                 if first and nxt and d["probability"] >= nxt else "")
        st.markdown(ground + ratio, unsafe_allow_html=True)
        st.markdown("<div class='sub'>Why it fits <span class='muted'>· click a finding for its evidence</span></div>",
                    unsafe_allow_html=True)
        fits = [fit(x) for x in g.get("supports", [])]
        for k, x in enumerate(fits[:3]):
            freq = ("" if x["freq"] is None else
                    f", {x['freq']}% have '{x['via']}' (broader term)" if x["via"] else
                    f", in {x['freq']}% of patients")
            paper = "  📄" if any(r.startswith("PMID") for ev in x["item"].get("evidence", []) for r in ev.get("refs", [])) else ""
            with st.popover(f"{DOTS[x['strength']]}  {x['finding']}{freq}{paper}", width="stretch"):
                st.caption(f"{x['strength'].capitalize()} evidence")
                evidence_links(x["item"], f"{d['id']}-fit{k}", quotes)
        if not fits:
            st.caption("No finding points to this disease on its own; it is ranked on the profile and similar patients.")
        notes = []
        if g.get("against"):
            notes.append(tag("Counts against", "against") + ", ".join(html.escape(plain(x["text"]).rstrip("."))
                                                                      for x in g["against"][:3]))
        miss = [fit(x) for x in g.get("expected_but_missing", [])]
        if miss:
            notes.append(tag("Usually seen, not recorded", "missing") + ", ".join(
                f"{html.escape(x['finding'].lower())}" + (f" ({x['freq']}%)" if x["freq"] else "") for x in miss[:3]))
        near = d.get("similar")
        if near and near.get("shared"):
            papers = ", ".join(f"<a href='https://pubmed.ncbi.nlm.nih.gov/{html.escape(x.split(':')[-1])}/' target='_blank'>"
                               f"{html.escape(x)}</a>" for x in near.get("papers", [])[:2])
            shared = ", ".join(html.escape(x.lower()) for x in near["shared"][:4])
            extra = len(near["shared"]) - 4
            notes.append(tag("Similar published patient", "hpo") + f"shares {shared}"
                         + (f" and {extra} more" if extra > 0 else "") + (f" ({papers})" if papers else ""))
        if notes:
            st.markdown("<div class='notes'>" + "<br>".join(notes) + "</div>", unsafe_allow_html=True)
        b1, b2, b3 = st.columns([1.3, 1, 1.6], vertical_alignment="center")
        if picked:
            if b1.button("Unpick", key=f"unpick-{d['id']}", width="stretch"):
                actions["picked"] = None
                st.rerun()
        elif b1.button("Pick as most likely", key=f"pick-{d['id']}", type="primary", width="stretch"):
            actions["picked"] = d["id"]
            st.rerun()
        if b2.button("Rule out", key=f"rej-{d['id']}", width="stretch"):
            actions["rejected"].append(d["id"])
            if picked:
                actions["picked"] = None
            st.rerun()
        omim = d["id"].split(":")[-1] if d["id"].startswith("OMIM") else None
        orpha = d["id"].split(":")[-1] if d["id"].startswith("ORPHA") else None
        b3.markdown("<span class='small'>Read more: " +
                    (f"<a href='https://omim.org/entry/{omim}' target='_blank'>OMIM</a> · " if omim else "") +
                    (f"<a href='https://www.orpha.net/en/disease/detail/{orpha}' target='_blank'>Orphanet</a> · " if orpha else "") +
                    f"<a href='https://www.ncbi.nlm.nih.gov/books/NBK1116/?term={urlquote(d['name'])}' "
                    f"target='_blank'>GeneReviews</a></span>", unsafe_allow_html=True)
        k_rm = len(d["removed"])
        with st.expander(f"All {n_kept} checked statements" + (f" · {k_rm} hidden" if k_rm else "")):
            st.caption("Every statement was written from the evidence and checked against it; statements that failed "
                       "are hidden. The tags say where the evidence comes from.")
            for sec, (title, tone) in SECTIONS.items():
                sents = g.get(sec, [])
                if not sents:
                    continue
                st.markdown(f"<div class='sub'>{tag(title, tone)}</div>", unsafe_allow_html=True)
                for j, x in enumerate(sents):
                    srcs = (["patient record"] if any(ev["id"].startswith("P") for ev in x.get("evidence", [])) else []) \
                        + list(x.get("sources") or [])
                    c1, c2 = st.columns([5, 1])
                    c1.markdown(f"{html.escape(plain(x['text']))}<br>{source_chips(srcs)}", unsafe_allow_html=True)
                    with c2.popover("Evidence"):
                        evidence_links(x, f"{d['id']}-{sec}{j}", quotes)
            if d["removed"]:
                st.markdown(f"<div class='sub'>{tag(f'Hidden by the checks ({k_rm})', 'missing')}</div>",
                            unsafe_allow_html=True)
                for x in d["removed"]:
                    st.caption(f"{x['text']}  ({x['reason']})")

    def compare(top, second):
        with st.expander(f"Compare with #2, {short(second['name'], 40)}"):
            c1, c2 = st.columns(2)
            for col, d in ((c1, top), (c2, second)):
                fits = [fit(x) for x in (d.get("grounded") or {}).get("supports", [])]
                rows = [f"{DOTS[x['strength']]} {html.escape(x['finding'])}"
                        + (f" <span class='muted'>({x['freq']}%)</span>" if x["freq"] is not None else "") for x in fits[:4]]
                miss = ", ".join(html.escape(fit(x)["finding"].lower())
                                 for x in (d.get("grounded") or {}).get("expected_but_missing", [])[:2])
                col.markdown(f"<b>{html.escape(d['name'])}</b>, {pct(d['probability'])}"
                             "<div class='cmp'>" + ("<br>".join(rows) or "<span class='muted'>no finding points to it alone</span>")
                             + "</div>" + (f"<span class='small'>Usually seen but not recorded: {miss}</span>" if miss else ""),
                             unsafe_allow_html=True)

    def disease_list():
        lst = a["combined"]
        top = lst[0]
        nxt = lst[1]["probability"] if len(lst) > 1 else None
        with card("hero"):
            st.markdown(f"<div class='hero {'rejected' if top['id'] in actions['rejected'] else ''}'><div class='row'>"
                        f"<div><div class='eyebrow' style='margin:0'>Most likely</div>"
                        f"<div class='hname'>{html.escape(top['name'])}</div>{status(top)}</div>"
                        f"<div class='num'><b>{pct(top['probability'])}</b><span>model estimate among<br>"
                        f"{a['n_diseases']:,} rare diseases</span></div></div>"
                        f"<div class='bar'><div style='width:{max(2, top['probability'] * 100):.0f}%'></div></div></div>",
                        unsafe_allow_html=True)
            details(top, nxt, first=True)
            if len(lst) > 1 and top["id"] not in actions["rejected"]:
                compare(top, lst[1])
        for t in a["truth"]:
            if t.get("own_paper_only") and (t.get("rank") or 0) > 1:
                n = len(t["own_paper_only"])
                st.markdown(f"<div class='how'><b>Why the diagnosis reported in the paper, {html.escape(t['name'])}, is "
                            f"#{t['rank']} here:</b> {n} of this patient's {len(a['present'])} findings ("
                            + html.escape(", ".join(x.lower() for x in t["own_paper_only"]))
                            + f") are linked to {html.escape(t['name'])} only by this patient's own paper. That paper is "
                            "removed before scoring, so the result cannot copy the answer from it.</div>",
                            unsafe_allow_html=True)
        if len(lst) > 1:
            st.markdown("<div class='sect'>Other possibilities</div>", unsafe_allow_html=True)
            for n, d in enumerate(lst[1:], 2):
                tag_ = ("  · your pick" if actions["picked"] == d["id"] else "  · ruled out" if d["id"] in actions["rejected"]
                        else "  · reported in the paper" if d["id"] in {t["id"] for t in a["truth"]} else "")
                syn = "  · cancer syndrome" if d["cps"] else ""
                with st.expander(f"{n}.  {short(d['name'], 60)}  **{pct(d['probability'])}**{syn}{tag_}"):
                    st.markdown(status(d) + f"<div class='bar'><div style='width:{max(2, d['probability'] * 100):.0f}%'>"
                                "</div></div>", unsafe_allow_html=True)
                    details(d)

    def findings_tab():
        dropped = a["read"]["dropped"]
        st.caption("If something was read wrongly, remove it and the results update."
                   + (f" {len(dropped)} removed by you." if dropped else ""))
        for i, t in enumerate(present + absent):
            c1, c2 = st.columns([7, 1], vertical_alignment="center")
            status_ = "present" if t["id"] in by_id else "absent"
            q = quotes.get(f"{t['id']}|{status_}")
            words = f"<span class='small'>“{html.escape(q[:90])}”</span>" if q else ""
            c1.markdown((tag("Present", "supports") if status_ == "present" else tag("Absent", "against"))
                        + (tag("Tumour", "refer") if t.get("tumour") else "")
                        + f"<b>{html.escape(t['term'])}</b> {words}", unsafe_allow_html=True)
            if c2.button("Remove", key=f"drop-{i}-{t['id']}", width="stretch"):
                if run(dict(spec, dropped=sorted(set(dropped) | {t["id"]}))):
                    st.rerun()
        if dropped and st.button("Restore all findings"):
            if run(dict(spec, dropped=[])):
                st.rerun()

    def how_tab():
        st.markdown("- **Germline referral** has three levels. **Refer**: a testing guideline or criterion is met. "
                    "**Consider review**: no criterion is met, but most of the ranker's probability is on cancer "
                    "predisposition syndromes. **Low**: neither.\n"
                    "- **The order** combines the evidence of each finding, how well all the findings match each "
                    "disease's known features, and published patients with the disease who had similar findings.\n"
                    f"- **The %** is the model's estimate for each disease among {a['n_diseases']:,} rare diseases, "
                    "calibrated on held-out published patients. It ranks the diseases; it is not a clinical "
                    "probability. Look-alike diseases share the chance, so compare the diseases with each other.\n"
                    "- **●●● ●●○ ●○○** show how strongly a finding points to the disease (likelihood ratio of at "
                    "least 100, 10 or 3).\n"
                    "- **✓ statements checked**: every sentence of the explanation was checked against the evidence "
                    "it cites. Sentences that failed are hidden and listed with the reason.\n"
                    "- **Pick as most likely** and **Rule out** record your judgement. Entering a test or gene result "
                    "updates the list.")
        st.markdown("<div class='how'>How this was produced: "
                    + ("findings read from the note by the hoofbeats rules reader and entered by hand; "
                       if a["read"]["note_read"] else "findings entered by hand; ")
                    + "tumour results read from the note; diseases ordered by the combined ranker (findings, disease "
                      "profiles and similar published patients); explanations written from the evidence and checked "
                      f"sentence by sentence; HPO {HPO_RELEASE}, Phenopacket Store {STORE_RELEASE}"
                    + (", with this patient's own papers removed" if a["papers"] else "") + ".</div>",
                    unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([2.3, 1], gap="large")
    with left:
        gene_demo(a)
        tabs = st.tabs(["Diagnoses", "Cancer syndromes", "Guidelines and evidence",
                        f"Findings read ({len(present) + len(absent)})", "How it works"])
        with tabs[0]:
            disease_list()
        with tabs[1]:
            syndromes_tab(a)
        with tabs[2]:
            criteria_tab(a)
        with tabs[3]:
            findings_tab()
        with tabs[4]:
            how_tab()
    with right:
        st.markdown("<div class='eyebrow' style='margin-top:4px'>Next steps</div>", unsafe_allow_html=True)
        nt = a.get("next_tests") or {"separate": [], "diseases": {}}

        def test_line(x):
            return (f"**{x['test'][:1].upper() + x['test'][1:]}**  \n<span class='small'>Looks for "
                    + html.escape(", ".join(t["name"] for t in x["terms"][:2]).lower())
                    + f". If positive: {x['post_test_if_positive']:.0%}. "
                    f"If negative: {x['post_test_if_negative']:.1%}. Effort {x['burden']} of 5.</span>")
        picked = next((d for d in a["combined"] if d["id"] == actions["picked"]), None)
        with card("next"):
            if a["genes"]:
                st.markdown(f"A pathogenic variant was reported in **{', '.join(a['genes'])}**. It supports the "
                            "diseases of that gene, but the ranking cannot confirm a diagnosis.")
                st.caption("Check the report (variant, zygosity, inheritance) against the findings, then record your "
                           "decision with Pick as most likely.")
            elif picked:
                genes = sorted(engine().r.db.disease_genes.get(picked["id"], ()))
                st.markdown(f"To confirm or rule out **{picked['name']}**")
                st.markdown(f"**Germline testing of {', '.join(genes)}**" if genes else "No gene is known for this disease.")
                for x in nt["diseases"].get(picked["id"], [])[:3]:
                    st.markdown(test_line(x), unsafe_allow_html=True)
                miss = [fit(x)["finding"] for x in (picked.get("grounded") or {}).get("expected_but_missing", [])[:3]]
                if miss:
                    st.markdown("<span class='small'>Also check for: " + html.escape(", ".join(miss).lower()) + "</span>",
                                unsafe_allow_html=True)
            elif nt["separate"]:
                st.markdown("<div class='sub' style='margin-top:0'>Tests that best tell the top diseases apart</div>",
                            unsafe_allow_html=True)
                names = {d["id"]: d["name"] for d in a["combined"]}
                for x in nt["separate"]:
                    parts = ", ".join(f"{short(names[d].split(',')[0], 28)} {pct(p)}" for d, p in x["p_pos"].items() if d in names)
                    st.markdown(f"**{x['test'][:1].upper() + x['test'][1:]}**  \n<span class='small'>Looks for "
                                + html.escape(", ".join(t["name"] for t in x["terms"][:2]).lower())
                                + f". Positive in: {parts}. Effort {x['burden']} of 5.</span>", unsafe_allow_html=True)
                st.caption("Pick a disease to see the tests that confirm or rule it out.")
            else:
                st.markdown("<div class='sub' style='margin-top:0'>Findings that best tell the top diseases apart</div>",
                            unsafe_allow_html=True)
                for x in a["next_findings"][:4]:
                    st.markdown(f"**{x['term']}**  \n<span class='small'>{x['bits']:.2f} bits of information</span>",
                                unsafe_allow_html=True)
                st.caption("Pick a disease to see how to confirm it.")
        offered = {x["test"]: x for x in (nt["diseases"].get(picked["id"], []) if picked else []) + nt["separate"]
                   if x["terms"]}
        done = {x["test"] for x in spec.get("tests", [])}
        offered = {k: v for k, v in offered.items() if k not in done}
        if offered:
            with card("testform"):
                with st.form("test_result", clear_on_submit=True, border=False):
                    st.markdown("<div class='sub' style='margin-top:0'>Enter a test result</div>", unsafe_allow_html=True)
                    name = st.selectbox("Test", list(offered), index=None, placeholder="Choose a suggested test")
                    res = st.radio("Result", ["positive", "negative"], horizontal=True, index=None)
                    if st.form_submit_button("Update the diagnosis", type="primary", width="stretch"):
                        if not name or not res:
                            st.error("Choose a test and a result first; nothing was changed.")
                        else:
                            x = offered[name]
                            row = {"test": name, "result": res, "terms": [t["id"] for t in x["terms"]],
                                   "finding": x["terms"][0]["name"] if res == "positive" else
                                   ", ".join(t["name"] for t in x["terms"])}
                            if run(dict(spec, tests=spec.get("tests", []) + [row])):
                                st.rerun()
        with card("geneform"):
            with st.form("result", clear_on_submit=True, border=False):
                st.markdown("<div class='sub' style='margin-top:0'>Enter a gene result</div>", unsafe_allow_html=True)
                gene = st.selectbox("Gene with a pathogenic or likely pathogenic variant", gene_names(HPO_RELEASE),
                                    index=None, placeholder="Choose a gene")
                if st.form_submit_button("Update the diagnosis", type="primary", width="stretch"):
                    if not gene:
                        st.error("Choose a gene first; nothing was changed.")
                    elif run(dict(spec, genes=sorted(set(spec["genes"]) | {gene}))):
                        st.rerun()
        if spec.get("tests") or a["genes"]:
            with card("entered"):
                if spec.get("tests"):
                    st.markdown("<div class='sub' style='margin-top:0'>Test results entered</div>", unsafe_allow_html=True)
                    for x in spec["tests"]:
                        st.markdown(f"- {x['test']}: {x['result']} <span class='small'>(recorded as "
                                    + ("present: " if x["result"] == "positive" else "absent: ")
                                    + html.escape(x["finding"].lower()) + ")</span>", unsafe_allow_html=True)
                    if st.button("Clear test results", width="stretch"):
                        if run(dict(spec, tests=[])):
                            st.rerun()
                if a["genes"]:
                    st.markdown("<div class='sub' style='margin-top:0'>Results entered</div>", unsafe_allow_html=True)
                    for g in a["genes"]:
                        st.markdown(f"- {g}: pathogenic")
                    if st.button("Clear gene results", width="stretch"):
                        ss.gene_demo = None
                        if run(dict(spec, genes=[])):
                            st.rerun()
        st.download_button("Download a summary for the chart", a["summary"] + "\n\nDecision support only, not a diagnosis. "
                           + time.strftime("Created %Y-%m-%d %H:%M") + "\n", width="stretch",
                           file_name=f"hoofbeats_oncology_{key}.txt", mime="text/plain")
        if st.button("Start a new patient", width="stretch"):
            ss.form = {k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v) for k, v in FORM.items()}
            ss.assessment, ss.spec, ss.gene_demo = None, None, None
            go("patient")
    disclaimer()


def page_evidence():
    stepper(None)
    ev, spec = ss.get("evidence"), ss.get("spec") or {}
    if st.button("Back to the diagnosis"):
        go("results")
    if not ev:
        st.info("Choose a piece of evidence on the diagnosis page.")
        return
    text = spec.get("note", "")
    st.title("Clinical note")
    st.markdown(f"Finding: **{html.escape(ev['title'])}**. The highlighted words are where it was read from.")
    i = text.find(ev["quote"])
    body = (html.escape(text[:i]) + f"<mark>{html.escape(ev['quote'])}</mark>" + html.escape(text[i + len(ev['quote']):])
            if i >= 0 else html.escape(text))
    st.markdown(f"<div class='doc'>{body}</div>", unsafe_allow_html=True)
    st.caption("Highlighted: the sentence the system read this finding from.")


def md_table(head, rows):
    return ("| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n"
            + "\n".join("| " + " | ".join(str(x) for x in r) + " |" for r in rows))


def top(cell):
    return cell.split(" (")[0]


def page_validation():
    stepper(None)
    if st.button("Back"):
        go(ss.get("back_to", "patient"))
    st.title("How well the cancer predisposition check works")
    ev = evaluation()
    if not ev:
        st.info("Run python -m onco evaluate to create results/evaluation.json.")
        return
    st.markdown("<p class='muted' style='max-width:820px'>All results come from published patients in Phenopacket "
                "Store, not clinic patients. Before a published patient is scored, every fact backed only by that "
                "patient's own paper is removed, so the system cannot recognise the paper instead of the patient. The "
                "tuning used the syndromes on the dev side of the split; the tables below use the other side. Top-1 / "
                "Top-10: how often the right disease is first / in the first ten; brackets are 95% intervals.</p>",
                unsafe_allow_html=True)
    md = (ROOT / "results/evaluation.md").read_text() if (ROOT / "results/evaluation.md").exists() else ""
    groups = [("held cps", "Syndrome patients without a tumour yet"), ("held cps + tumour", "Syndrome patients with a tumour"),
              ("held other + tumour", "Tumour patients with another rare disease")]
    cols = st.columns(3)
    for col, (k, title) in zip(cols, groups):
        rows = ev.get(k) or []
        n = re.search(rf"## {re.escape(k.replace('held ', 'held, '))} \((\d+) patients, (\d+) diseases\)", md)
        with col, card(f"val-{k}"):
            st.markdown(f"<div class='sub' style='margin-top:0'>{title}</div>" + (
                f"<div class='small'>{n.group(1)} patients, {n.group(2)} diseases</div>" if n else ""),
                unsafe_allow_html=True)
            st.markdown(md_table(["", "Top-1 %", "Top-10 %", "MRR"], rows))

    st.markdown("<div class='sect'>Referral level and germline genes</div>", unsafe_allow_html=True)
    c1, c2 = st.columns([2, 3], gap="large")
    flag = ev.get("held flag") or []
    c1.markdown(md_table(["Measure", "Held-out"], flag))
    f = dict(flag)
    sens, spec = number(f.get("sensitivity, CPS patients")), number(f.get("specificity, other tumour patients"))
    c2.markdown(f"The referral threshold ({ev.get('threshold', 0):.1%} of the probability on syndromes) was set for "
                "90% sensitivity on the dev syndromes and tested once on the held-out side.\n\n"
                + (f"- **False flags.** {100 - spec:.0f}% of tumour patients with another rare disease reach a "
                   "referral level.\n" if spec is not None else "")
                + (f"- **Missed syndromes.** {100 - sens:.0f}% of syndrome patients stay *Low*.\n" if sens is not None else "")
                + "- Family history criteria and tumour results raise the level too; they were not part of this test.\n"
                "- The level is a prompt to look closer, not a screening test.")

    st.markdown("<div class='sect'>Where it is weak</div>", unsafe_allow_html=True)
    tum = {r[0]: r for r in ev.get("held cps + tumour") or []}
    weak = ""
    if "ranker" in tum and "combined" in tum and number(tum["combined"][1]) < number(tum["ranker"][1]):
        weak = (f"- **Patients who already have a tumour**: the combined ranking puts the right syndrome first less "
                f"often than the findings alone (Top-1 {top(tum['combined'][1])}% against {top(tum['ranker'][1])}%), "
                "because similar published patients pull towards other syndromes with the same tumour.\n")
    st.markdown(weak +
                "- **One tumour alone rarely settles the syndrome.** Several syndromes share each tumour type; a gene "
                "result, the family history or more findings are what tell them apart.\n"
                "- **Family history criteria are approximations**: without a pedigree, generations and sides of the "
                "family are not checked, and their false-flag rate has not been measured.\n"
                "- **Syndromes known from a single paper** cannot be found once that paper is removed.\n"
                "- **Published cases are richer and more typical than everyday notes**, and the held-out side has few "
                "syndromes, so the intervals are wide. Results on clinic patients are not yet available.")

    with st.expander("Dev side (used for tuning)"):
        for k, title in [("dev cps", "Syndrome patients without a tumour yet"), ("dev cps + tumour", "Syndrome patients with a tumour"),
                         ("dev other + tumour", "Tumour patients with another rare disease")]:
            st.markdown(f"<div class='sub'>{title}</div>", unsafe_allow_html=True)
            st.markdown(md_table(["", "Top-1 %", "Top-10 %", "MRR"], ev.get(k) or []))
        st.markdown(md_table(["Measure", "Dev"], ev.get("dev flag") or []))

    st.markdown("<div class='sect'>Reviewed cases</div>", unsafe_allow_html=True)
    notes = {x["case"]: x for x in load_json(ROOT / "configs/demo_cases.json", {}).get("cases", [])}
    demo = load_json(ROOT / "results/demo.json", [])
    if not demo:
        st.info("The reviewed cases are not available on this server.")
    rows = []
    for c in demo:
        pmid = c["papers"][0].split(":")[-1] if c.get("papers") else ""
        rk = c.get("ranks") or {}
        x = notes.get(c["case"], {})
        rows.append((f"[PMID {pmid}](https://pubmed.ncbi.nlm.nih.gov/{pmid}/)" if pmid else c["case"],
                     ", ".join(t["name"] for t in c["truth"]), ", ".join(c.get("genes") or []),
                     *(str(rk.get(k) or "–") for k in ("ranker", "combined", "combined + gene", "among syndrome families")),
                     x.get("verdict", c.get("verdict", ""))))
    if rows:
        st.markdown(md_table(["Case", "Syndrome", "Gene", "Ranker", "Combined", "Combined + gene", "Among families", "Verdict"], rows))
        st.caption("Rank of the right syndrome among the rare diseases, from the curated findings of each published "
                   "patient with its own papers removed.")
        for c in demo:
            x = notes.get(c["case"])
            if x:
                st.markdown(f"<div class='notes'><b>{html.escape(', '.join(t['name'] for t in c['truth']))}</b> "
                            f"({html.escape(x['verdict'].lower())}): {html.escape(x['note'])}</div>", unsafe_allow_html=True)
    disclaimer()


{"patient": page_patient, "clinical": page_clinical, "results": page_results,
 "evidence": page_evidence, "validation": page_validation}.get(ss.page, page_patient)()
