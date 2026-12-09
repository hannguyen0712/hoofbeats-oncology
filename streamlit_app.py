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
ONCOLOGY_EXAMPLES = {"examples/published/carney_complex.json": "Cardiac myxoma, Cushing syndrome, lip pigmentation",
                     "examples/published/men2a.json": "Thyroid nodule, high calcitonin, pheochromocytoma",
                     "examples/published/men1.json": "Pituitary macroadenoma, gastrinoma, thymoma",
                     "examples/published/peutz_jeghers.json": "Lip and mouth freckles, hamartomatous polyps",
                     "examples/published/rhabdoid_predisposition.json": "Atypical teratoid/rhabdoid tumour, schwannoma"}
GENE_DEMO = {"examples/published/men2a.json": "RET", "examples/published/rhabdoid_predisposition.json": "SMARCB1"}
SOURCE_STYLE = {"patient record": ("Patient record", "#B45309", "#FEF3C7"),
                "paper": ("HPO annotation, from a paper", "#1D4ED8", "#DBEAFE"),
                "database entry": ("HPO annotation, from OMIM or Orphanet", "#1D4ED8", "#DBEAFE")}
SECTIONS = {"supports": "What fits", "against": "What does not fit", "expected_but_missing": "Usually present, not recorded"}
DOTS = {"very strong": "●●●", "strong": "●●○", "moderate": "●○○", "weak": "○○○"}
FORM = {"case_id": "", "age": None, "sex": "unknown", "setting": "", "example": "", "note": "", "present": [],
        "absent": [], "other_terms": [], "genes": "", "family": []}

st.set_page_config(page_title="Hoofbeats oncology · cancer predisposition", page_icon="🦓", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:ital,wght@0,400;0,700;1,400&display=swap');
:root{--ink:#1B1D33;--hema:#3B3486;--hema-wash:#EEEDF8;--eosin:#A93A63;--eosin-wash:#F8EAF0;--ok:#1C6B4F;
      --ok-wash:#E3F2EB;--line:#E3E4EC;--muted:#5F6380;--paper:#FFFFFF;--panel:#F6F6FA}
html, body, p, li, label, input, textarea, button, h1, h2, h3, h4,
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"], [data-baseweb="tab"] {
  font-family:'Atkinson Hyperlegible', system-ui, -apple-system, 'Segoe UI', sans-serif !important}
.block-container{padding-top:2.2rem;max-width:1280px}
h1{font-weight:700;letter-spacing:-0.01em;color:var(--ink)}
.brand{display:flex;align-items:center;gap:10px;margin:0 0 6px 0}
.brand b{font-size:1.2rem;color:var(--ink)}
.brand span{color:var(--muted);font-size:0.9rem;margin-left:4px}
.mark{width:20px;height:20px;border-radius:5px;flex:none;
      background:repeating-linear-gradient(135deg,var(--ink) 0 3px,var(--paper) 3px 6px);border:1px solid var(--ink)}
.stepper{display:flex;margin:0 0 22px 0;border-bottom:1px solid var(--line)}
.step{padding:10px 0 9px 0;margin-right:30px;color:var(--muted);font-size:0.92rem;border-bottom:3px solid transparent;
      margin-bottom:-1px}
.step b{font-weight:700}
.step.on{color:var(--ink);border-bottom-color:var(--hema)}
.step.done{color:var(--ok)}
.pt{display:flex;align-items:baseline;gap:14px;flex-wrap:wrap}
.pt h2{font-size:1.6rem;margin:0;padding:0;color:var(--ink);font-weight:700}
.chips{margin:2px 0 10px 0}
.chip{display:inline-block;border-radius:6px;padding:2px 9px;margin:4px 5px 0 0;font-size:0.84rem;
      background:var(--panel);border:1px solid var(--line);color:var(--ink)}
.chip.no{background:var(--eosin-wash);border-color:transparent;color:var(--eosin)}
.chip.more{background:transparent;border-style:dashed;color:var(--muted)}
[class*="st-key-hero"]{position:relative;padding-left:30px !important;overflow:hidden}
[class*="st-key-hero"]::before{content:'';position:absolute;left:0;top:0;bottom:0;width:12px;
      background:repeating-linear-gradient(135deg,var(--hema) 0 4px,var(--paper) 4px 8px)}
.hero .lbl{color:var(--muted);font-size:0.9rem}
.hero .name{font-size:1.65rem;font-weight:700;color:var(--ink);line-height:1.2;margin:2px 0 6px 0}
.hero .num{float:right;text-align:right;margin:0 0 6px 18px;max-width:40%}
.hero .num b{display:block;font-size:2.3rem;line-height:1;color:var(--hema);font-variant-numeric:tabular-nums}
.hero .num span{color:var(--muted);font-size:0.8rem}
.bar{height:8px;background:var(--hema-wash);border-radius:4px;overflow:hidden;margin:10px 0 10px 0;clear:both}
.bar > div{height:100%;background:var(--hema)}
.ground{display:inline-block;border-radius:6px;padding:3px 10px;font-size:0.82rem;font-weight:700;color:var(--ok);
        background:var(--ok-wash);margin:0 12px 6px 0}
.ratio{color:var(--hema);font-size:0.88rem;font-weight:700}
.sub{font-weight:700;color:var(--ink);margin:12px 0 4px 0}
.sharebar{height:10px;background:var(--panel);border:1px solid var(--line);border-radius:5px;overflow:hidden;margin:8px 0 2px 0}
.sharebar > div{height:100%}
.genefam{font-size:0.8rem;color:var(--muted);margin:6px 0 0 0}
.ba{font-size:0.9rem;margin:4px 0 0 0;padding-left:20px}
.ba li{margin:2px 0}
.synrow{padding:7px 0;border-bottom:1px solid var(--line)}
.sub .muted{font-weight:400}
.sect{font-weight:700;color:var(--ink);font-size:1.05rem;margin:22px 0 6px 2px}
.lit{border-left:3px solid var(--hema);padding:4px 0 4px 10px;margin:6px 0 4px 0;font-size:0.92rem;line-height:1.5}
.lit mark{background:#FDE68A;color:var(--ink);padding:0 2px;border-radius:3px}
.how{color:var(--muted);font-size:0.82rem;line-height:1.5;margin:20px 0 0 2px}
.rail{font-weight:700;color:var(--ink);font-size:1.15rem;margin:6px 0 8px 2px}
.notes{color:var(--muted);font-size:0.88rem;line-height:1.55;margin:8px 0 10px 0}
.notes b{color:var(--ink);font-weight:700}
.cmp{line-height:1.6;margin:4px 0 8px 0}
.muted{color:var(--muted);font-size:0.86rem}
.pill{display:inline-block;border-radius:6px;padding:2px 9px;font-size:0.78rem;font-weight:700;margin:2px 6px 4px 0}
.pill.ok{color:var(--paper);background:var(--ok)}
.pill.pick{color:var(--hema);background:var(--hema-wash)}
.pill.out{color:var(--muted);background:var(--panel);border:1px solid var(--line)}
.rejected{opacity:0.45}
.doc{font-family:ui-monospace,Menlo,monospace;font-size:0.84rem;line-height:1.6;white-space:pre-wrap;
     background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:10px 12px;color:var(--ink)}
.doc mark{background:#FDE68A;color:var(--ink);padding:0 2px;border-radius:3px;outline:2px solid #CA8A04}
.src{display:inline-block;border-radius:5px;padding:0 7px;font-size:0.72rem;font-weight:700;margin:2px 4px 0 0}
[data-testid='stAppDeployButton']{display:none}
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


def build_case(spec: dict):
    e = engine()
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
    return c, quotes, read, named, fam, drop


@st.cache_resource(max_entries=16, show_spinner=False)
def case_for(spec_json: str):
    return build_case(json.loads(spec_json))[0]


def check_one(spec_json: str, d: str, section: str, sentence: str, other: str | None = None) -> dict:
    """Run the evidence checks on one sentence for disease d of this patient (the 'try to break it' panel)."""
    from dataclasses import replace
    from onco import part4
    from onco.try_checker import mistakes
    e, c = engine(), case_for(spec_json)
    r, bare = e.r, replace(c, genes=[])
    pack = part4.build_pack(r, bare, d, c.leak)
    name = r.db.names[d]
    kept, removed = part4.check_trace({section: [sentence]}, pack, r, bare, [name], c.leak,
                                      sorted(r.db.disease_genes.get(d, ())))
    k = [v for vs in kept.values() for v in vs]
    return {"ok": bool(k), "reason": removed[0]["reason"] if removed else "", "grade": k[0]["grade"] if k else "",
            "shown": k[0]["text"] if k else "", "repaired": k[0].get("repaired", []) if k else [],
            "mistakes": mistakes(sentence, pack, name, other)}


@st.cache_data(show_spinner=False)
def model_traces() -> dict:
    """Model-written explanations of the examples' top diseases (scripts/llm_examples_onco.py), by (example, disease)."""
    out = {}
    for f in sorted((ROOT / "results/llm_onco").glob("examples_*.jsonl")):
        if f.name == "examples_prompts.jsonl":
            continue
        for line in f.read_text().splitlines():
            if line.strip():
                x = json.loads(line)
                if any(x["trace"].values()):
                    out.setdefault((x["example"], x["disease"]), []).append(x)
    return out


@st.cache_data(show_spinner="Checking the model's sentences...", max_entries=64)
def model_checked(spec_json: str, d: str, trace_json: str, pack_json: str) -> dict:
    """The current Part 4 checks on a model's explanation, against this patient's evidence as it is now."""
    from dataclasses import replace
    from onco import part4
    e, c = engine(), case_for(spec_json)
    r, bare = e.r, replace(c, genes=[])
    pack = part4.build_pack(r, bare, d, c.leak)
    kept, removed = part4.check_trace(json.loads(trace_json), pack, r, bare, [r.db.names[d]], c.leak,
                                      sorted(r.db.disease_genes.get(d, ())))
    return {"kept": kept, "removed": removed,
            "same_evidence": {k: v.text for k, v in pack.items()} == json.loads(pack_json)}


@st.cache_data(show_spinner="Reading the findings and ranking the diseases...", max_entries=64)
def analyse(spec_json: str) -> dict:
    spec, e = json.loads(spec_json), engine()
    c, quotes, read, named, fam, drop = build_case(spec)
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


def stepper(active):
    if PUBLIC_DEMO:
        st.warning("Public demo. Do not enter real patient information: anything typed here is processed on a "
                   "shared cloud server. Use the examples or published cases.")
    order = ["patient", "clinical", "results"]
    labels = [("1", "Patient"), ("2", "Findings"), ("3", "Diagnosis")]
    idx = order.index(active) if active in order else 2
    st.markdown("<div class='brand'><span class='mark'></span><b>Hoofbeats oncology</b><span>Cancer predisposition "
                "screening from a patient's findings, with every explanation checked against its evidence</span></div>",
                unsafe_allow_html=True)
    st.markdown("<div class='stepper'>" + "".join(
        f"<div class='step {'on' if i == idx else 'done' if i < idx else ''}'>{'✓' if i < idx else a}&nbsp; <b>{b}</b></div>"
        for i, (a, b) in enumerate(labels)) + "</div>", unsafe_allow_html=True)


def page_patient():
    stepper("patient")
    st.title("New patient")
    st.markdown("<span class='muted'>Enter who the patient is and what you found. Hoofbeats checks for a cancer "
                "predisposition syndrome, lists the likely diseases with the evidence for each, and suggests germline "
                "genes to test.</span>", unsafe_allow_html=True)
    f = ss.form
    st.markdown("<div class='sub'>Try a published patient with a cancer predisposition syndrome</div>", unsafe_allow_html=True)
    for col, (ex, label) in zip(st.columns(len(ONCOLOGY_EXAMPLES)), ONCOLOGY_EXAMPLES.items()):
        if col.button(label, key=f"ex-{ex}", width="stretch"):
            fill_form(load_json(ROOT / ex, {}), example=ex)
            go("clinical")
    st.caption("De-identified patients from published case reports, with the findings curated by Phenopacket Store. "
               "Each patient's own paper is removed from the knowledge base before scoring, so the system cannot "
               "recognise the paper instead of the patient.")
    if st.button("How well does the cancer predisposition check work?"):
        ss.back_to = "patient"
        go("validation")
    st.markdown("<div class='sub'>Or enter a new patient</div>", unsafe_allow_html=True)
    with st.form("patient"):
        c1, c2, c3 = st.columns(3)
        case_id = c1.text_input("Patient ID (no names)", value=f["case_id"], placeholder="e.g. clinic-0042")
        age = c2.number_input("Age (years)", min_value=0, max_value=120, value=int(f["age"]) if f["age"] is not None else None,
                              placeholder="e.g. 17")
        sexes = ["unknown", "female", "male", "other"]
        sex = c3.selectbox("Sex", sexes, index=sexes.index(f["sex"]) if f["sex"] in sexes else 0)
        setting = st.text_input("Clinic or setting (optional)", value=f["setting"], placeholder="e.g. cancer genetics clinic")
        if st.form_submit_button("Next: enter the findings", type="primary"):
            if not case_id.strip():
                st.error("Please enter a patient ID.")
            else:
                f.update(case_id=re.sub(r"[^A-Za-z0-9_-]+", "-", case_id.strip()), age=age, sex=sex, setting=setting,
                         example="" if case_id.strip() != f["case_id"] else f["example"])
                go("clinical")
    st.caption("Decision support only: the system helps you review a case; it does not replace clinical judgement "
               "and gives no treatment advice. Nothing entered here is stored after the browser session ends.")


def page_clinical():
    stepper("clinical")
    f = ss.form
    who = " ".join(x for x in (f"{f['age']}-year-old" if f["age"] is not None else "", f["sex"] if f["sex"] != "unknown" else "") if x)
    st.title("Findings")
    st.caption(f"Patient {f['case_id'] or 'unnamed'}" + (f" · {who}" if who else "") + (f" · {f['setting']}" if f["setting"] else ""))
    names = hpo_terms(HPO_RELEASE)

    with st.container(border=True):
        st.markdown("**Clinical note** <span class='muted'>· write as you normally would; you can check and correct "
                    "what was read on the next page</span>", unsafe_allow_html=True)
        note = st.text_area("Clinical note", value=f["note"], height=200, label_visibility="collapsed",
                            placeholder="History, examination, pathology and anything else, in your own words. "
                                        "Negations such as 'no café-au-lait macules' are understood.")
        if not note_reader():
            st.caption("On this server the note is read for tumour results (MMR, SDHB, INI1, BRG1, DICER1) only; "
                       "pick the findings below. Findings are read from the note when the main hoofbeats repo is "
                       "installed next to this one.")
        c1, c2 = st.columns(2)
        present = c1.multiselect("Symptoms, signs or tumours present", list(names), default=f["present"], placeholder="Type to search")
        absent = c2.multiselect("Checked and absent", list(names), default=f["absent"], placeholder="Type to search")
        if f["other_terms"]:
            st.caption(f"Also kept from the example: {len(f['other_terms'])} finding(s) marked as family history or uncertain.")

    with st.expander("Genes (optional)" + (" · entered" if f["genes"] else ""), expanded=bool(f["genes"])):
        genes = st.text_input("Known germline gene results (pathogenic variants)", value=f["genes"], placeholder="e.g. TP53")

    with st.expander("Family history of cancer (optional)" + (" · entered" if f["family"] else ""),
                     expanded=bool(f["family"])):
        family = st.data_editor(f["family"] or [{"relative": None, "cancer": None, "age": None}],
                                num_rows="dynamic", width="stretch", key="family_editor",
                                column_config={"relative": st.column_config.SelectboxColumn("Relative", options=RELATIVES),
                                               "cancer": st.column_config.TextColumn("Cancer", help="e.g. breast cancer, osteosarcoma"),
                                               "age": st.column_config.NumberColumn("Age at diagnosis", min_value=0, max_value=120)})
        st.caption("Checked against the Chompret, Amsterdam II-style and NCCN-style criteria; meeting one raises the "
                   "referral level to germline review suggested. Relatives' cancers also count in the disease ranking, "
                   "weighted by how closely related they are.")

    b2, b1, _gap = st.columns([1.1, 0.5, 5])
    back = b1.button("Back")
    submit = b2.button("Find likely diagnoses", type="primary")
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
                st.error("No findings were recognised. Pick them from the lists above.")
                return
            go("results")


def plain(sentence):
    s = re.sub(r"\s*\[[^\]]*\b[PK]\d+\b[^\]]*\]?\s*$", "", sentence).strip()
    s = re.sub(r"\.?\s*LR [\d.]+\.?$", ".", s)
    s = re.sub(r"^Has '([^']+)';", r"The patient has \1;", s)
    s = re.sub(r"^Lacks '([^']+)',", r"The patient does not have \1,", s)
    return s.rstrip(".") + "."


def source_chips(sources):
    return "".join(f"<span class='src' style='color:{fg};background:{bg}'>{html.escape(lbl)}</span>"
                   for lbl, fg, bg in (SOURCE_STYLE.get(s, (s, "#5F6380", "#F6F6FA")) for s in sources))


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
            st.markdown(f"**From the patient record:** {html.escape(plain(ev['text']))}")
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
            st.markdown("**From the HPO annotations** (disease features curated from the papers listed): "
                        + html.escape(plain(ev["text"])), unsafe_allow_html=True)
            for ref in ev.get("refs", [])[:4]:
                link = ref_link(ref, finding)
                if link:
                    st.link_button(link[0], link[1], width="stretch")


ONC_LEVEL = {"suggested": ("Germline review suggested", "#A93A63", "#F8EAF0"),
             "raised": ("Germline review suggested", "#3B3486", "#EEEDF8"),
             "low": ("Low", "#1C6B4F", "#E3F2EB")}
TIERS = {"criteria": ("Refer: guideline criterion met", "#A93A63", "#F8EAF0",
                      "A testing guideline or criterion below is met; each one names its source."),
         "pattern": ("Consider genetics review", "#3B3486", "#EEEDF8",
                     "No guideline criterion is met, but the findings point to a cancer predisposition syndrome."),
         "low": ("Low", "#1C6B4F", "#E3F2EB",
                 "No criterion is met and the findings do not point to a syndrome. This does not rule one out.")}


def level_note(level):
    flag = dict(evaluation().get("held flag", []))
    sens, spec = number(flag.get("sensitivity, CPS patients")), number(flag.get("specificity, other tumour patients"))
    if sens is None or spec is None:
        return "Run python -m onco evaluate to measure this level."
    if level == "low":
        return (f"About {100 - sens:.0f}% of syndrome patients scored this low on held-out published patients, so it "
                "makes a syndrome less likely but does not rule it out.")
    if level == "raised":
        return "Raised by the family history or a tumour result below; these rules were not part of the held-out test."
    return (f"On held-out published patients, {sens:.0f}% of syndrome patients reach this level, and "
            f"{100 - spec:.0f}% of tumour patients without one.")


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
            f"<span class='muted' style='font-size:0.85rem'>{entries}</span><br>"
            f"<span class='muted'>{spec or 'no tumour types annotated'}</span>")


def oncology_card(a):
    fl = a["flag"]
    tumours = [t["term"] for t in a["present"] if t["tumour"]]
    if fl.get("tier") in TIERS:
        level = fl["tier"]
        label, fg, bg, tier_note = TIERS[level]
    else:
        level = "suggested" if fl["share"] >= fl["threshold"] else "raised" if fl["refer"] else "low"
        (label, fg, bg), tier_note = ONC_LEVEL[level], None
    quiet = level == "low" and not tumours
    box = st.expander(f"Cancer predisposition check: {label.lower()}") if quiet else st.container(border=True)
    with box:
        st.markdown(f"<div class='sect' style='margin-top:0'>Cancer predisposition check "
                    f"<span class='pill' style='color:{fg};background:{bg}'>{html.escape(label)}</span></div>"
                    f"<div class='muted'>{html.escape(tier_note or level_note(level))} {fl['share']:.0%} of the ranker's probability "
                    f"is on cancer predisposition syndromes ("
                    + (f"consider review from {fl['tier_threshold']:.0%} when no criterion is met" if "tier" in fl
                       else f"referral threshold {fl['threshold']:.1%}") + ")"
                    + (f"; tumours read: {html.escape(', '.join(tumours))}" if tumours else "; no tumour read")
                    + ".</div>", unsafe_allow_html=True)
        st.markdown(f"<div class='sharebar'><div style='width:{max(1, fl['share'] * 100):.0f}%;background:{fg}'></div></div>"
                    f"<div class='muted' style='font-size:0.82rem'>Share of probability on cancer predisposition "
                    f"syndromes: <b>{fl['share']:.0%}</b></div>", unsafe_allow_html=True)
        c1, c2 = st.columns([3, 2])
        rows = [f"<li>{syndrome_row(x, 5)}</li>" for x in a["syndromes"]]
        c1.markdown("<div class='sub'>Leading syndromes</div><ol style='margin:0;padding-left:20px'>" + "".join(rows) + "</ol>"
                    "<div class='how' style='margin-top:6px'>Grouped by syndrome family, with the catalogue entries "
                    "underneath. Tumour types annotated in HPO, not lifetime risks: "
                    "<b>bold</b> = present in this patient, <s>struck</s> = recorded absent.</div>", unsafe_allow_html=True)
        hit = set(a["genes"])
        bold = " style='border-color:#3B3486;font-weight:700'"
        c2.markdown("<div class='sub'>Germline genes to consider</div>"
                    + ("<div class='chips' style='margin:0 0 4px 0'>" + "".join(
                        f"<span class='chip'{bold if g in hit else ''}>{html.escape(g)}</span>" for g in a["panel"])
                       + "</div>" if a["panel"] else
                       "<span class='muted'>none</span>")
                    + "<div class='muted' style='font-size:0.82rem'>From the leading syndrome families, plus any "
                      "family history criteria and tumour results below.</div>", unsafe_allow_html=True)
        rules = fl.get("rules") or []
        if rules:
            st.markdown("<div class='sub'>Family history criteria met</div><ul style='margin:0;padding-left:20px'>"
                        + "".join(f"<li><b>{html.escape(x['rule'])}</b>: {html.escape(x['reason'])} "
                                  f"<span class='muted'>({html.escape(', '.join(x['genes']))})</span></li>" for x in rules)
                        + "</ul><div class='muted' style='font-size:0.85rem'>Approximations without a pedigree "
                          "(generations and sides of the family are not checked). Meeting one raises the level to "
                          "germline review suggested.</div>", unsafe_allow_html=True)
        whole = fl.get("patient_rules") or []
        if whole:
            st.markdown("<div class='sub'>Whole-patient criteria met</div><ul style='margin:0;padding-left:20px'>"
                        + "".join(f"<li><b>{html.escape(x['rule'])}</b>: {html.escape(x['reason'])} "
                                  + (f"<span class='muted'>({html.escape(', '.join(x['genes']))})</span>" if x["genes"] else "")
                                  + f"<br><span class='muted' style='font-size:0.8rem'><i>{html.escape(x['source'])}</i></span></li>"
                                  for x in whole)
                        + "</ul><div class='muted' style='font-size:0.85rem'>Each criterion raises the level to germline "
                          "review suggested.</div>", unsafe_allow_html=True)
        y = fl.get("yield")
        if y:
            top = sorted(y["by_gene"].items(), key=lambda kv: -kv[1])[:3]
            st.markdown(f"<div class='sub'>Expected germline testing yield: {y['yield']:.0%}</div>"
                        f"<div class='muted' style='font-size:0.85rem'>The chance a germline panel finds a pathogenic variant, "
                        f"starting from {y['prior']:.0%} in unselected patients with cancer; driven by "
                        f"{html.escape(y['driver'])}"
                        + (" (largest contributions: " + ", ".join(f"{g} {v:.1%}" for g, v in top if v >= 0.005) + ")"
                           if any(v >= 0.005 for _, v in top) else "")
                        + ". Estimated from published cohorts, not calibrated on clinic patients.</div>", unsafe_allow_html=True)
        ev = [x for x in fl.get("age_evidence") or [] if x["lr"] >= 1.5 or x["lr"] <= 0.67]
        if ev:
            st.markdown("<div class='sub'>Tumour type and age against published carrier risks</div>"
                        "<div class='muted' style='font-size:0.85rem'>" + "; ".join(
                            f"<b>{html.escape(x['gene'])}</b>: {html.escape(x['tumour'].lower())} "
                            f"{'more' if x['lr'] > 1 else 'less'} likely in carriers ({x['lr']:.1f}x)" for x in ev[:6])
                        + ". Among cancer patients of the same age, from carrier cohorts (Li-Fraumeni: Mai 2016; "
                          "Lynch: Prospective Lynch Syndrome Database; BRCA1/2: Antoniou 2003) and SEER. These add to the "
                          "ranking of the matching syndromes.</div>", unsafe_allow_html=True)
        ped = [x for x in fl.get("pedigree_evidence") or [] if x["lr"] >= 1.5]
        if ped:
            st.markdown("<div class='sub'>Family history under dominant inheritance</div>"
                        "<div class='muted' style='font-size:0.85rem'>How much more likely the relatives' cancers are if the "
                        "patient carries each gene: " + "; ".join(f"<b>{html.escape(x['gene'])}</b> {x['lr']:.1f}x" for x in ped[:6])
                        + ". Each relative's cancers are weighed by age, by the same tables, and by the chance that relative "
                          "shares the variant; relatives on one side of the family support the variant coming from that "
                          "side. Ages not given are taken as 50. This adds to the ranking of the matching syndromes.</div>",
                        unsafe_allow_html=True)
        pm = fl.get("premm5")
        if pm and pm["lynch_cancer"]:
            st.markdown(f"<div class='sub'>PREMM5 for Lynch syndrome: {pm['probability']:.1%} "
                        + ("<span class='pill' style='color:#A93A63;background:#F8EAF0'>test</span>" if pm["test"] else "")
                        + "</div><div class='muted' style='font-size:0.85rem'>Chance of a pathogenic variant in MLH1, "
                          "MSH2/EPCAM, MSH6 or PMS2 from age, sex and the patient's and relatives' cancers (Kastrinos et "
                          "al., J Clin Oncol 2017). Testing is supported from 2.5%. The record's age is taken as the age "
                          "at diagnosis.</div>", unsafe_allow_html=True)
        rel = [x for x in a.get("relatives") or [] if x["relative"]]
        if rel:
            st.markdown("<div class='muted' style='font-size:0.85rem'>Relatives' cancers counted in the ranking: " + "; ".join(
                f"{html.escape(x['relative'])}: {html.escape(', '.join(x['terms']) or 'not recognised')}"
                + (f" at {x['age']:g}" if x["age"] is not None else "") for x in rel) + "</div>", unsafe_allow_html=True)
        elif tumours and not a["read"]["family_terms"]:
            st.caption("Add the family history on the findings page to check the Chompret, Amsterdam II-style and "
                       "NCCN-style criteria.")
        if a["read"]["family_terms"]:
            st.caption("Family history read from the note, counted as one relative of unknown degree: "
                       + ", ".join(x["term"] for x in a["read"]["family_terms"]) + ".")
        alone = fl.get("tumour_rules") or []
        if alone:
            st.markdown("<div class='sub'>The patient's tumours meet a testing guideline</div><ul style='margin:0;padding-left:20px'>"
                        + "".join(f"<li><b>{html.escape(x['rule'])}</b>: {html.escape(x['reason'])} "
                                  f"<span class='muted'>({html.escape(', '.join(x['genes']))})</span><br>"
                                  f"<span class='muted' style='font-size:0.85rem'><i>{html.escape(x['source'])}</i></span></li>"
                                  for x in alone)
                        + "</ul><div class='muted' style='font-size:0.85rem'>Guidelines recommend germline testing for "
                          "every patient with these tumours, whatever the family history. Age limits use the age on the "
                          "record as the age at diagnosis. The Revised Bethesda criteria call for tumour MSI or "
                          "mismatch-repair testing first. Meeting one raises the level to at least germline review "
                          "suggested.</div>", unsafe_allow_html=True)
        marks = fl.get("markers") or []
        if marks:
            st.markdown("<div class='sub'>Tumour results that point to a germline cause</div><ul style='margin:0;padding-left:20px'>"
                        + "".join(f"<li><b>{html.escape(m['marker'].capitalize())}</b> "
                                  f"<span class='muted'>({html.escape(', '.join(m['families']))}; about {m['p']:.0%} of such "
                                  f"tumours are germline)</span><br><span class='muted' style='font-size:0.85rem'>"
                                  f"“{html.escape(m['evidence'])}”<br>{html.escape(m.get('basis', ''))} "
                                  f"<i>{html.escape(m.get('source', ''))}</i></span></li>" for m in marks)
                        + "</ul><div class='muted' style='font-size:0.85rem'>Read from the note and weighted by tumour type; "
                          "results in tumour types without a cited germline fraction are not used. A tumour result raises "
                          "the level to germline review suggested; for MLH1 loss, MLH1 promoter methylation or "
                          "BRAF testing usually comes first.</div>", unsafe_allow_html=True)
        if a.get("after_gene"):
            c2.markdown(f"<div class='sub'>With the reported gene ({html.escape(', '.join(a['genes']))})</div><ol style='margin:0;padding-left:20px'>"
                        + "".join(f"<li>{html.escape(x['name'])}</li>" for x in a["after_gene"]) + "</ol>", unsafe_allow_html=True)
        st.caption("Validated on published case reports, not on clinic patients. Decision support only.")
        if st.button("See the evidence and the weak spots", key="to-validation"):
            ss.back_to = "results"
            go("validation")


def syndromes_only(a):
    st.caption(f"The same ranking, keeping only the {a['n_syndromes']} cancer predisposition syndromes and grouping "
               "their catalogue entries into syndrome families.")
    for n, x in enumerate(a["syndromes_only"], 1):
        st.markdown(f"<div class='synrow'>{n}. {syndrome_row(x, 4)}</div>", unsafe_allow_html=True)
    st.markdown("<div class='how'>Tumour types annotated in HPO, not lifetime risks: <b>bold</b> = present in this "
                "patient, <s>struck</s> = recorded absent.</div>", unsafe_allow_html=True)


def gene_demo(a):
    gene = GENE_DEMO.get(ss.form.get("example"))
    shown = ss.get("gene_demo")
    if shown and a.get("after_gene"):
        with st.container(border=True):
            st.markdown(f"<div class='sect' style='margin-top:0'>Before and after: {html.escape(shown['gene'])}: "
                        "pathogenic variant</div>", unsafe_allow_html=True)
            b, c = st.columns(2)
            b.markdown("<div class='sub'>Findings only</div><ol class='ba'>" + "".join(
                f"<li>{html.escape(x['name'])}</li>" for x in shown["before"]) + "</ol>", unsafe_allow_html=True)
            c.markdown(f"<div class='sub'>With {html.escape(shown['gene'])}: pathogenic</div><ol class='ba'>" + "".join(
                f"<li>{html.escape(x['name'])}"
                + (f" <span class='muted'>· was #{shown['ranks'][x['id']]}</span>" if shown["ranks"].get(x["id"]) not in (None, i)
                   else " <span class='muted'>· new</span>" if x["id"] not in shown["ranks"] else "")
                + "</li>" for i, x in enumerate(a["after_gene"], 1)) + "</ol>", unsafe_allow_html=True)
            st.caption("A pathogenic variant supports a diagnosis but does not confirm it on its own: check the report "
                       "against the findings. Clear the gene result (right) to go back.")
        return
    if not gene or a["genes"]:
        return
    with st.container(border=True):
        c1, c2 = st.columns([3, 1])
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
    h1, h2, h3 = st.columns([5, 1.5, 1.1], vertical_alignment="center")
    h1.markdown(f"<div class='pt'><h2>{html.escape(who.capitalize() or 'Patient')}</h2>"
                f"<span class='muted'>Patient {html.escape(key)}: {len(present)} finding{'' if len(present) == 1 else 's'} present, "
                f"{len(absent)} checked and absent{cite}</span></div>", unsafe_allow_html=True)
    with h2.popover("How to read this page", width="stretch"):
        st.markdown("- **The cancer predisposition check** puts the patient in a referral level from the share of the "
                    "ranker's probability on the cancer predisposition syndromes, the family history criteria and any "
                    "tumour results read from the note.\n"
                    "- **The order** combines the evidence of each finding, how well all the findings match each "
                    "disease's known features, and published patients with the disease who had similar findings.\n"
                    "- **The %** is the model's estimate for each disease among "
                    f"{a['n_diseases']:,} rare diseases, calibrated on held-out published patients as in the main "
                    "hoofbeats site. It ranks the diseases; it is not a clinical probability. Look-alike diseases "
                    "share the chance, so compare the diseases with each other.\n"
                    "- **●●● ●●○ ●○○** show how strongly a finding points to the disease "
                    "(likelihood ratio of at least 100, 10 or 3).\n"
                    "- **✓ statements checked**: every sentence of the explanation was checked against the evidence "
                    "it cites. Sentences that failed are hidden and listed under *Hidden by the checks*.\n"
                    "- **Click a finding** to see its evidence and the papers behind it.\n"
                    "- **Pick as most likely** and **Rule out** record your judgement. **Enter a gene result** "
                    "updates the list.\n"
                    "- Decision support only: it does not replace clinical judgement.")
    if h3.button("Edit findings", width="stretch"):
        go("clinical")

    shown_chips = present[:10]
    chips = "".join(f"<span class='chip'>{html.escape(t['term'])}</span>" for t in shown_chips) + \
        "".join(f"<span class='chip no'>no {html.escape(t['term'].lower())}</span>" for t in absent[:4])
    more = len(present) - len(shown_chips) + max(0, len(absent) - 4)
    if more:
        chips += f"<span class='chip more'>{more} more</span>"
    st.markdown(f"<div class='chips'>{chips}</div>", unsafe_allow_html=True)
    if ss.get("stale"):
        st.warning("The last update failed, so these results are from before it. Fix the problem and run it again.")
    if spec and spec["note"].strip() and not a["read"]["note_read"]:
        st.caption("The note was read for tumour results only; findings come from the lists on the findings page.")
    if len(present) < 3:
        st.warning(f"Insufficient evidence: only {len(present)} finding{'' if len(present) == 1 else 's'} present. "
                   "The list below is a weak starting point, not a differential; add more findings.")
    oncology_card(a)
    gene_demo(a)

    dropped = a["read"]["dropped"]
    with st.expander(f"Check and correct what was read ({len(present) + len(absent)} finding"
                     f"{'' if len(present) + len(absent) == 1 else 's'}" + (f", {len(dropped)} removed by you)" if dropped else ")")):
        st.caption("If something was read wrongly, remove it and the list of diseases updates.")
        for i, t in enumerate(present + absent):
            c1, c2 = st.columns([7, 1], vertical_alignment="center")
            status = "present" if t["id"] in by_id else "absent"
            q = quotes.get(f"{t['id']}|{status}")
            words = f"“{q[:80]}”" if q else ""
            c1.markdown(f"{'✓' if status == 'present' else '✕'} {html.escape(t['term'])} <span class='muted'>"
                        f"{', '.join(x for x in ('' if status == 'present' else 'absent', 'tumour' if t.get('tumour') else '', words) if x)}"
                        "</span>", unsafe_allow_html=True)
            if c2.button("Remove", key=f"drop-{i}-{t['id']}", width="stretch"):
                if run(dict(spec, dropped=sorted(set(dropped) | {t["id"]}))):
                    st.rerun()
        if dropped and st.button("Restore all findings"):
            if run(dict(spec, dropped=[])):
                st.rerun()

    def boxed(k):
        try:
            return st.container(border=True, key=k)
        except TypeError:
            return st.container(border=True)

    def short(name, n=48):
        return name if len(name) <= n else name[:n - 1].rstrip(" ,") + "…"

    def status(d):
        if actions["picked"] == d["id"]:
            return "<span class='pill pick'>Your pick</span>"
        if d["id"] in actions["rejected"]:
            return "<span class='pill out'>Ruled out</span>"
        if d["id"] in {t["id"] for t in a["truth"]}:
            return "<span class='pill ok'>Diagnosis reported in the paper</span>"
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
        ground = (f"<span class='ground'>✓ {n_kept} statement{'' if n_kept == 1 else 's'} checked against the evidence"
                  + (f", {len(d['removed'])} hidden" if d["removed"] else "") + "</span>")
        ratio = (f"<span class='ratio'>{d['probability'] / nxt:.1f} times as likely as the next disease</span>"
                 if first and nxt and d["probability"] >= nxt else "")
        st.markdown(ground + ratio, unsafe_allow_html=True)
        st.markdown("<div class='sub'>Why it fits <span class='muted'>(click a finding to see its evidence)</span></div>",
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
            notes.append("<b>Counts against:</b> " + ", ".join(html.escape(plain(x["text"]).rstrip(".")) for x in g["against"][:3]))
        miss = [fit(x) for x in g.get("expected_but_missing", [])]
        if miss:
            notes.append("<b>Usually seen but not recorded:</b> " + ", ".join(
                f"{html.escape(x['finding'].lower())}" + (f" ({x['freq']}%)" if x["freq"] else "") for x in miss[:3]))
        near = d.get("similar")
        if near and near.get("shared"):
            papers = ", ".join(f"<a href='https://pubmed.ncbi.nlm.nih.gov/{html.escape(x.split(':')[-1])}/' target='_blank'>"
                               f"{html.escape(x)}</a>" for x in near.get("papers", [])[:2])
            shared = ", ".join(html.escape(x.lower()) for x in near["shared"][:4])
            extra = len(near["shared"]) - 4
            notes.append(f"<b>Most similar published patient with it:</b> shares {shared}"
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
        b3.markdown("<span class='muted'>Read more: " +
                    (f"<a href='https://omim.org/entry/{omim}' target='_blank'>OMIM</a>, " if omim else "") +
                    (f"<a href='https://www.orpha.net/en/disease/detail/{orpha}' target='_blank'>Orphanet</a>, " if orpha else "") +
                    f"<a href='https://www.ncbi.nlm.nih.gov/books/NBK1116/?term={urlquote(d['name'])}' "
                    f"target='_blank'>GeneReviews</a></span>", unsafe_allow_html=True)
        with st.expander("Full explanation"):
            k_rm = len(d["removed"])
            st.caption(f"Every statement was checked against its evidence (written from the evidence); {k_rm} failed and "
                       f"{'is' if k_rm == 1 else 'are'} hidden. The tags say where the evidence comes from.")
            for sec, title in SECTIONS.items():
                sents = g.get(sec, [])
                if not sents:
                    continue
                st.markdown(f"<div class='sub'>{title}</div>", unsafe_allow_html=True)
                for j, x in enumerate(sents):
                    srcs = (["patient record"] if any(ev["id"].startswith("P") for ev in x.get("evidence", [])) else []) \
                        + list(x.get("sources") or [])
                    c1, c2 = st.columns([5, 1])
                    c1.markdown(f"{html.escape(plain(x['text']))}<br>{source_chips(srcs)}", unsafe_allow_html=True)
                    with c2.popover("Evidence"):
                        evidence_links(x, f"{d['id']}-{sec}{j}", quotes)
            if d["removed"]:
                with st.expander(f"Hidden by the checks ({k_rm})"):
                    for x in d["removed"]:
                        st.caption(f"{x['text']}  ({x['reason']})")
        model_view(d)
        if first:
            try_checker(d, g)

    def model_view(d):
        from onco.try_checker import readable
        rows = model_traces().get((ss.form.get("example"), d["id"])) if ss.get("spec") else None
        if not rows:
            return
        with st.expander("Written by a language model, then checked"):
            names = [x["model"] for x in rows]
            m = (st.radio("Model", names, horizontal=True, key=f"mv-m-{d['id']}",
                          format_func=lambda n: n.split("/")[-1]) if len(rows) > 1 else names[0])
            x = rows[names.index(m)]
            res = model_checked(json.dumps(ss.spec, sort_keys=True), d["id"], json.dumps(x["trace"], sort_keys=True),
                                json.dumps(x["pack"], sort_keys=True))
            n_k = sum(len(v) for v in res["kept"].values())
            n_r = len(res["removed"])
            st.caption(f"{m.split('/')[-1]} wrote these sentences from the same numbered evidence. The checks kept "
                       f"{n_k} and removed {n_r}; only the kept ones would be shown to a clinician."
                       + ("" if res["same_evidence"] else " The findings have changed since it wrote them, so they "
                          "were checked against the current evidence."))
            for sec, title in SECTIONS.items():
                if not res["kept"].get(sec):
                    continue
                st.markdown(f"<div class='sub'>{title}</div>", unsafe_allow_html=True)
                for y in res["kept"][sec]:
                    fix = (f"<br><span class='muted'>Repaired: {html.escape('; '.join(y['repaired']))}</span>"
                           if y.get("repaired") else "")
                    st.markdown(f"✓ {html.escape(y['text'])}{fix}", unsafe_allow_html=True)
            if res["removed"]:
                st.markdown("<div class='sub'>Removed by the checks</div>", unsafe_allow_html=True)
                for y in res["removed"]:
                    st.markdown(f"<span style='color:#9B1C1C'>✗ <s>{html.escape(y['text'])}</s></span><br>"
                                f"<span class='muted'>{html.escape(readable(y['reason']))}</span>",
                                unsafe_allow_html=True)

    def try_checker(d, g):
        from onco.try_checker import readable
        sents = [(sec, x["text"]) for sec in SECTIONS for x in g.get(sec, [])]
        if not sents or not ss.get("spec"):
            return
        spec_json = json.dumps(ss.spec, sort_keys=True)
        other = next((x["name"] for x in a["combined"] if x["id"] != d["id"] and x.get("cps")), None)
        with st.expander("Try to break the explanation"):
            st.caption("Every sentence above passed the evidence checks. Pick one, plant a mistake (or edit it yourself) "
                       "and see whether the checks catch it. Numbers in brackets are the evidence items it cites.")
            i = st.selectbox("Sentence", range(len(sents)), format_func=lambda j: sents[j][1],
                             key=f"tc-s-{d['id']}")
            sec, base = sents[i]
            plan = check_one(spec_json, d["id"], sec, base, other)["mistakes"]
            kind = st.radio("Plant a mistake", ["No change", *plan], horizontal=True, key=f"tc-k-{d['id']}-{i}")
            text = st.text_area("Sentence to check", value=plan.get(kind, base), height=90,
                                key=f"tc-t-{d['id']}-{i}-{kind}")
            if st.button("Check this sentence", key=f"tc-b-{d['id']}", type="primary"):
                res = check_one(spec_json, d["id"], sec, text, other)
                if res["ok"]:
                    msg = f"Kept ({res['grade']})."
                    if res["repaired"]:
                        msg += " Shown after a harmless repair: " + "; ".join(res["repaired"]) + "."
                    st.success(msg)
                else:
                    st.error(f"Removed. {readable(res['reason'])}.")

    def compare(top, second):
        with st.expander(f"Compare with number 2, {short(second['name'], 40)}"):
            c1, c2 = st.columns(2)
            for col, d in ((c1, top), (c2, second)):
                fits = [fit(x) for x in (d.get("grounded") or {}).get("supports", [])]
                rows = [f"{DOTS[x['strength']]} {html.escape(x['finding'])}"
                        + (f" <span class='muted'>({x['freq']}%)</span>" if x["freq"] is not None else "") for x in fits[:4]]
                miss = ", ".join(html.escape(fit(x)["finding"].lower())
                                 for x in (d.get("grounded") or {}).get("expected_but_missing", [])[:2])
                col.markdown(f"<b>{html.escape(d['name'])}</b>, {pct(d['probability'])}"
                             "<div class='cmp'>" + ("<br>".join(rows) or "<span class='muted'>no finding points to it alone</span>")
                             + "</div>" + (f"<span class='muted'>Usually seen but not recorded: {miss}</span>" if miss else ""),
                             unsafe_allow_html=True)

    def disease_list():
        lst = a["combined"]
        top = lst[0]
        nxt = lst[1]["probability"] if len(lst) > 1 else None
        with boxed("hero_rare"):
            st.markdown(f"<div class='hero {'rejected' if top['id'] in actions['rejected'] else ''}'>"
                        f"<div class='num'><b>{pct(top['probability'])}</b><span>model estimate among "
                        f"{a['n_diseases']:,} rare diseases</span></div>"
                        f"<div class='lbl'>Most likely</div>"
                        f"<div class='name'>{html.escape(top['name'])}</div>{status(top)}"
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
                tag = {"<span class='pill pick'>Your pick</span>": "  (your pick)",
                       "<span class='pill out'>Ruled out</span>": "  (ruled out)",
                       "<span class='pill ok'>Diagnosis reported in the paper</span>": "  (reported in the paper)"}.get(status(d), "")
                syn = "  · cancer syndrome" if d["cps"] else ""
                with st.expander(f"{n}.  {short(d['name'], 60)}{syn}  **{pct(d['probability'])}**{tag}"):
                    st.markdown(status(d) + f"<div class='bar'><div style='width:{max(2, d['probability'] * 100):.0f}%'>"
                                "</div></div>", unsafe_allow_html=True)
                    details(d)

    left, right = st.columns([3, 2], gap="large")
    with left:
        tabs = st.tabs(["Rare diseases", "Cancer syndromes only"])
        with tabs[0]:
            disease_list()
        with tabs[1]:
            syndromes_only(a)
        st.markdown("<div class='how'>How this was produced: "
                    + ("findings read from the note by the hoofbeats rules reader and entered by hand; "
                       if a["read"]["note_read"] else "findings entered by hand; ")
                    + "tumour results read from the note; diseases ordered by the combined ranker (findings, disease "
                      "profiles and similar published patients); explanations written from the evidence and checked "
                      f"sentence by sentence; HPO {HPO_RELEASE}, Phenopacket Store {STORE_RELEASE}"
                    + (", with this patient's own papers removed" if a["papers"] else "") + ".</div>",
                    unsafe_allow_html=True)
    with right:
        st.markdown("<div class='rail'>Next step</div>", unsafe_allow_html=True)
        nt = a.get("next_tests") or {"separate": [], "diseases": {}}

        def test_line(x):
            return (f"**{x['test'][:1].upper() + x['test'][1:]}**  \n<span class='muted'>Looks for "
                    + html.escape(", ".join(t["name"] for t in x["terms"][:2]).lower())
                    + f". If positive: {x['post_test_if_positive']:.0%}. "
                    f"If negative: {x['post_test_if_negative']:.1%}. Effort {x['burden']} of 5.</span>")
        picked = next((d for d in a["combined"] if d["id"] == actions["picked"]), None)
        with st.container(border=True):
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
                    st.markdown("<span class='muted'>Also check for: " + html.escape(", ".join(miss).lower()) + "</span>",
                                unsafe_allow_html=True)
            elif nt["separate"]:
                st.markdown("Tests that best tell the top diseases apart")
                names = {d["id"]: d["name"] for d in a["combined"]}
                for x in nt["separate"]:
                    parts = ", ".join(f"{short(names[d].split(',')[0], 28)} {pct(p)}" for d, p in x["p_pos"].items() if d in names)
                    st.markdown(f"**{x['test'][:1].upper() + x['test'][1:]}**  \n<span class='muted'>Looks for "
                                + html.escape(", ".join(t["name"] for t in x["terms"][:2]).lower())
                                + f". Positive in: {parts}. Effort {x['burden']} of 5.</span>", unsafe_allow_html=True)
                st.caption("Pick a disease to see the tests that confirm or rule it out.")
            else:
                st.markdown("Findings that best tell the top diseases apart")
                for x in a["next_findings"][:4]:
                    st.markdown(f"**{x['term']}**  \n<span class='muted'>{x['bits']:.2f} bits of information</span>",
                                unsafe_allow_html=True)
                st.caption("Pick a disease to see how to confirm it.")
        offered = {x["test"]: x for x in (nt["diseases"].get(picked["id"], []) if picked else []) + nt["separate"]
                   if x["terms"]}
        done = {x["test"] for x in spec.get("tests", [])}
        offered = {k: v for k, v in offered.items() if k not in done}
        if offered:
            with st.form("test_result", clear_on_submit=True):
                st.markdown("**Enter a test result**")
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
        with st.form("result", clear_on_submit=True):
            st.markdown("**Enter a gene result**")
            gene = st.selectbox("Gene with a pathogenic or likely pathogenic variant", gene_names(HPO_RELEASE), index=None,
                                placeholder="Choose a gene")
            if st.form_submit_button("Update the diagnosis", type="primary", width="stretch"):
                if not gene:
                    st.error("Choose a gene first; nothing was changed.")
                elif run(dict(spec, genes=sorted(set(spec["genes"]) | {gene}))):
                    st.rerun()
        if spec.get("tests"):
            st.markdown("**Test results entered**")
            for x in spec["tests"]:
                st.markdown(f"- {x['test']}: {x['result']} <span class='muted'>(recorded as "
                            + ("present: " if x["result"] == "positive" else "absent: ") + html.escape(x["finding"].lower())
                            + ")</span>", unsafe_allow_html=True)
            if st.button("Clear test results", width="stretch"):
                if run(dict(spec, tests=[])):
                    st.rerun()
        if a["genes"]:
            st.markdown("**Results entered**")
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


def page_evidence():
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
    st.caption("Yellow: the sentence the system read this finding from.")


def md_table(head, rows):
    return ("| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n"
            + "\n".join("| " + " | ".join(str(x) for x in r) + " |" for r in rows))


def top(cell):
    return cell.split(" (")[0]


def page_validation():
    if st.button("Back"):
        go(ss.get("back_to", "patient"))
    st.title("Evidence: how well the cancer predisposition check works")
    ev = evaluation()
    if not ev:
        st.info("Run python -m onco evaluate to create results/evaluation.json.")
        return
    st.markdown("<span class='muted'>All results come from published patients in Phenopacket Store, not clinic "
                "patients. Before a published patient is scored, every fact backed only by that patient's own paper is "
                "removed, so the system cannot recognise the paper instead of the patient. The tuning used the "
                "syndromes on the dev side of the split; the tables below use the other side. Top-1 / Top-10: how often "
                "the right disease is first / in the first ten; brackets are 95% intervals.</span>", unsafe_allow_html=True)
    md = (ROOT / "results/evaluation.md").read_text() if (ROOT / "results/evaluation.md").exists() else ""
    groups = [("held cps", "Syndrome patients without a tumour yet"), ("held cps + tumour", "Syndrome patients with a tumour"),
              ("held other + tumour", "Tumour patients with another rare disease")]
    for k, title in groups:
        rows = ev.get(k) or []
        n = re.search(rf"## {re.escape(k.replace('held ', 'held, '))} \((\d+) patients, (\d+) diseases\)", md)
        st.markdown(f"<div class='sub'>{title}" + (f" <span class='muted'>({n.group(1)} patients, {n.group(2)} diseases)"
                    "</span>" if n else "") + "</div>", unsafe_allow_html=True)
        st.markdown(md_table(["", "Top-1 %", "Top-10 %", "MRR"], rows))

    st.markdown("<div class='sect'>Referral level and germline genes</div>", unsafe_allow_html=True)
    c1, c2 = st.columns([2, 3])
    flag = ev.get("held flag") or []
    c1.markdown(md_table(["Measure", "Held-out"], flag))
    f = dict(flag)
    sens, spec = number(f.get("sensitivity, CPS patients")), number(f.get("specificity, other tumour patients"))
    c2.markdown(f"The referral threshold ({ev.get('threshold', 0):.1%} of the probability on syndromes) was set for "
                "90% sensitivity on the dev syndromes and tested once on the held-out side.\n\n"
                + (f"- **False flags.** {100 - spec:.0f}% of tumour patients with another rare disease reach *germline "
                   "review suggested*.\n" if spec is not None else "")
                + (f"- **Missed syndromes.** {100 - sens:.0f}% of syndrome patients stay *low*.\n" if sens is not None else "")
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


{"patient": page_patient, "clinical": page_clinical, "results": page_results,
 "evidence": page_evidence, "validation": page_validation}.get(ss.page, page_patient)()
