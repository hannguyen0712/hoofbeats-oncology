from __future__ import annotations

import base64
import gc
import hashlib
import html
import json
import os
import re
import shutil
import sys
import threading
import time
import traceback
import unicodedata
from pathlib import Path
from urllib.parse import quote as urlquote

import streamlit as st

from onco.cases import HPO_RELEASE, STORE_RELEASE, download, from_profile
from onco.engine import Engine, text as summary
from onco.predisposition import relatives_from_text
from onco import followup as onco_fu
from onco import images as onco_images
from onco import ehr as onco_ehr

ROOT = Path(__file__).resolve().parent
DATA = Path(os.environ.get("ONCO_DATA", ROOT / "data"))
PUBLIC_DEMO = os.environ.get("PUBLIC_DEMO") == "1"
# a FHIR server holding the published examples (scripts/make_fhir_bundles.py --load); unset: the bundled records
EHR_BASE = os.environ.get("EHR_FHIR_BASE", "").rstrip("/")
RELATIVES = ["mother", "father", "sister", "brother", "daughter", "son", "maternal grandmother", "maternal grandfather",
             "paternal grandmother", "paternal grandfather", "maternal aunt", "maternal uncle", "paternal aunt",
             "paternal uncle", "half-sister", "half-brother", "niece", "nephew", "cousin"]
ONCOLOGY_EXAMPLES = {"examples/published/li_fraumeni.json": "Breast cancer and sarcomas from 28; daughter with rhabdomyosarcoma",
                     "examples/published/carney_complex.json": "Cardiac myxoma, Cushing syndrome, lip pigmentation",
                     "examples/published/men2a.json": "Thyroid nodule, high calcitonin, pheochromocytoma",
                     "examples/published/men1.json": "Pituitary macroadenoma, gastrinoma, thymoma",
                     "examples/published/peutz_jeghers.json": "Lip and mouth freckles, hamartomatous polyps",
                     "examples/published/rhabdoid_predisposition.json": "Atypical teratoid/rhabdoid tumour, schwannoma"}


def gene_row(gene):
    """The result row the 'Add <gene>: pathogenic' demo button enters (warm_up analyses the same row ahead)."""
    return {"genes": [gene], "result": "variant found", "classification": "pathogenic", "zygosity": "not stated"}


GENE_DEMO = {"examples/published/li_fraumeni.json": "TP53", "examples/published/men2a.json": "RET", "examples/published/rhabdoid_predisposition.json": "SMARCB1"}
# Colour is used only where it means something. Each pastel is a background; the text on it is the dark shade of the
# same hue (contrast above 4.5:1). The brand teal is for buttons, links and the most-likely bar only.
# Neutral slate greys and one blue for actions. Colour carries meaning only for the referral level (red, amber, green);
# everything else is neutral, with a small coloured dot where a category needs telling apart.
TONE = {"refer": ("#B42318", "#FEF3F2", "#FECDCA"), "consider": ("#B54708", "#FFFAEB", "#FEDF89"),
        "low": ("#067647", "#ECFDF3", "#ABEFC6"),
        "supports": ("#E5837C",), "against": ("#B8433D",), "missing": ("#BEB1AF",), "record": ("#D9A441",),
        "hpo": ("#9B7FD4",), "brand": ("#E5837C",)}
SOURCE_STYLE = {"patient record": ("Patient record", "record"), "paper": ("HPO annotation · paper", "hpo"),
                "database entry": ("HPO annotation · OMIM or Orphanet", "hpo")}
SECTIONS = {"supports": ("What fits", "supports"), "against": ("What does not fit", "against"),
            "expected_but_missing": ("Usually present, not recorded", "missing")}
STRENGTH = {"very strong": ("Very strong", "#8E2A25", "#FADCD9"), "strong": ("Strong", "#9B3A34", "#FCE7E5"),
            "moderate": ("Moderate", "#6F5B59", "#F5EEED"), "weak": ("Weak", "#867876", "#F5F1F0")}


def strength_tag(level):
    label, fg, bg = STRENGTH[level]
    return f"<span class='str' style='color:{fg};background:{bg}'>{label}</span>"
FORM = {"case_id": "", "name": "", "age": None, "sex": "unknown", "setting": "", "example": "", "note": "", "present": [],
        "absent": [], "other_terms": [], "genes": "", "family": [], "images": {}, "dropped": []}
UPLOADS = Path(os.environ.get("ONCO_UPLOADS", ROOT / ".uploads"))     # images uploaded in this session (not in git)

st.set_page_config(page_title="Hoofbeats Oncology · cancer predisposition", page_icon="🦓", layout="wide",
                   initial_sidebar_state="expanded")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Fraunces:opsz,wght@9..144,500;9..144,600;9..144,700&display=swap');
:root{--ink:#2B1F1E;--text:#4B3B39;--muted:#7B6A68;--faint:#A99896;--line:#F2E1DE;--page:#FFF8F7;--card:#FFFFFF;
      --soft:#FDF3F2;--mint:#FBE3E1;--mint-2:#F4C5C1;--accent:#C2413B;--accent-ink:#9B2C27;--side:#FDEEEC;
      --btn:#E9928C;--btn-hover:#E27D76;--btn-ink:#3F1210}
html, body, p, li, label, input, textarea, button, h1, h2, h3, h4, summary,
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"], [data-baseweb="tab"] {
  font-family:'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif !important}
.stApp{background:var(--page)}
/* Streamlit's top bar (Fork / GitHub on Community Cloud) sits over the page: keep it slim, give it the page
   colour, and start the content below it so no page is cut at the top */
[data-testid="stHeader"]{height:2.75rem;min-height:2.75rem;background:var(--page)}
.block-container{padding-top:3.25rem;padding-bottom:3rem;max-width:1180px}
h1{font-family:'Fraunces', Georgia, serif !important;font-size:2rem !important;font-weight:600 !important;
   letter-spacing:-0.01em;color:var(--ink);padding:0 0 0.2rem 0 !important}
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li{line-height:1.6;color:var(--text)}
button [data-testid="stMarkdownContainer"] p, a [data-testid="stMarkdownContainer"] p{color:inherit !important}
[data-testid="stBaseButton-primary"], [data-testid="stBaseButton-primaryFormSubmit"]{background:var(--btn) !important;
      border:1px solid var(--btn) !important;color:var(--btn-ink) !important}
[data-testid="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primaryFormSubmit"]:hover{background:var(--btn-hover) !important;
      border-color:var(--btn-hover) !important;color:var(--btn-ink) !important}
.fitrow{display:flex;flex-wrap:wrap;align-items:center;gap:4px 10px;padding:2px 0}
.fitrow b{color:var(--ink);font-weight:700;font-size:0.95rem}
.fitrow .fq{flex-basis:100%;color:var(--muted);font-size:0.82rem}
.str{display:inline-block;border-radius:999px;padding:1px 10px;font-size:0.72rem;font-weight:700;letter-spacing:0.01em}
[data-testid="stCaptionContainer"]{color:var(--muted)}
a{color:var(--accent-ink) !important;text-decoration:none;font-weight:500}
a:hover{text-decoration:underline}
[data-testid='stAppDeployButton']{display:none}

/* sidebar */
[data-testid="stSidebar"]{background:var(--side);border-right:1px solid var(--mint-2)}
[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:0.4rem}
[data-testid="stSidebar"] .stButton button{background:#FFFFFF;border:1px solid var(--mint-2);color:var(--accent-ink);
      font-weight:600}
[data-testid="stSidebar"] .stButton button:hover{border-color:var(--accent);color:var(--accent-ink)}
.brand{display:flex;align-items:center;gap:11px;margin:0 0 26px 0}
.mark{width:36px;height:36px;border-radius:11px;flex:none;
      background:repeating-linear-gradient(135deg,var(--accent) 0 5px,#FFFFFF 5px 10px);border:2px solid var(--accent)}
.brand b svg{vertical-align:-3px;margin-left:5px}
.brand b{display:block;font-family:'Fraunces', Georgia, serif;font-size:1.15rem;color:var(--ink);font-weight:600;line-height:1.15}
.brand span{display:block;font-size:0.76rem;color:var(--muted);line-height:1.3}
.navlbl{font-size:0.68rem;font-weight:700;letter-spacing:0.09em;text-transform:uppercase;color:var(--muted);margin:0 0 8px 2px}
.st-key-navsteps{gap:3px}
[class*="st-key-nav-"]{position:relative;gap:0}
[class*="st-key-nav-"] > div:has(.stButton){position:absolute;inset:0;z-index:2;margin:0;width:100% !important;height:100% !important}
[class*="st-key-nav-"] .stButton, [class*="st-key-nav-"] .stButton > div,
[class*="st-key-nav-"] .stButton button{width:100% !important;height:100% !important;opacity:0;cursor:pointer}
.nv.link{transition:background .15s}
[class*="st-key-nav-"] > div:not(:has(.stButton)), [class*="st-key-democard-"] > div:not(:has(.stButton)){pointer-events:none}
[class*="st-key-nav-"]:hover .nv.link{background:#FFFFFF}
[class*="st-key-nav-"]:hover .nv.link b{color:var(--accent-ink)}
.nv{display:flex;gap:12px;align-items:flex-start;padding:10px;border-radius:11px;margin:0}
.nv i{font-style:normal;width:24px;height:24px;flex:none;border-radius:50%;display:flex;align-items:center;justify-content:center;
      font-size:0.74rem;font-weight:700;border:1.5px solid var(--mint-2);color:var(--muted);background:#FFFFFF}
.nv b{display:block;color:var(--muted);font-weight:600;font-size:0.9rem;line-height:1.25}
.nv small{display:block;color:var(--faint);font-size:0.76rem;line-height:1.35}
.nv.on{background:#FFFFFF;box-shadow:0 1px 3px rgba(90,35,30,0.08)}
.nv.on i{background:var(--accent);border-color:var(--accent);color:#FFFFFF}
.nv.on b{color:var(--ink)}
.nv.on small{color:var(--muted)}
.nv.done i{background:var(--mint);border-color:var(--mint);color:var(--accent-ink)}
.nv.done b{color:var(--text)}
.sidenote{font-size:0.74rem;line-height:1.55;color:var(--muted);margin:26px 0 0 0;padding-top:14px;border-top:1px solid var(--mint-2)}

/* landing */
.hero-l{background:linear-gradient(135deg,#FBDEDB 0%,#FFF1EF 60%,#FFFFFF 100%);border:1px solid var(--mint-2);
        border-radius:20px;padding:20px 28px 18px 28px}
.hero-l .kicker{display:inline-flex;align-items:center;gap:6px;background:#FFFFFF;border:1px solid var(--mint-2);color:var(--accent-ink);
        font-size:0.74rem;font-weight:700;border-radius:999px;padding:2px 11px;margin:0 0 10px 0}
.hero-l h1{font-size:2.1rem !important;line-height:1.1;margin:0 0 6px 0;padding:0 !important}
.hero-l p{font-size:1.04rem !important;color:var(--text);margin:0 !important;line-height:1.5}
.preview{background:#FFFFFF;border:1px solid var(--line);border-radius:16px;padding:14px 18px;margin:0 0 10px 0}
.preview .row{display:flex;gap:20px;flex-wrap:wrap;align-items:flex-end}
.preview .k{font-size:0.68rem;font-weight:700;letter-spacing:0.07em;text-transform:uppercase;color:var(--muted)}
.preview .v{font-weight:700;color:var(--ink);font-size:0.95rem}
.flow{display:grid;grid-template-columns:1fr 34px 1fr 34px 1fr;align-items:stretch;margin:10px 0 0 0}
.flow .arrow{display:flex;align-items:center;justify-content:center;color:var(--accent)}
.st3{display:flex;align-items:center;gap:13px;background:#FFFFFF;border:1px solid var(--line);border-radius:14px;padding:10px 14px}
.st3 .ic{width:40px;height:40px;border-radius:12px;background:var(--mint);color:var(--accent-ink);display:flex;
         align-items:center;justify-content:center;flex:none}
.st3 small{display:block;font-size:0.66rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--accent)}
.st3 b{display:block;color:var(--ink);font-size:0.98rem;font-weight:700;line-height:1.2}
.st3 span{display:block;color:var(--muted);font-size:0.8rem;line-height:1.35;margin-top:1px}
.h2{font-family:'Fraunces', Georgia, serif;font-size:1.25rem;font-weight:600;color:var(--ink);margin:12px 0 2px 0}
/* published-patient cards: the whole card is the button (an invisible st.button laid over it) */
[class*="st-key-democard-"]{position:relative;background:var(--card);border:1px solid var(--line);border-radius:16px;
      padding:10px 14px;box-shadow:0 1px 3px rgba(90,35,30,0.05);transition:border-color .15s, box-shadow .15s, transform .15s}
[class*="st-key-democard-"]:hover{border-color:var(--accent);box-shadow:0 4px 14px rgba(90,35,30,0.10);transform:translateY(-1px)}
[class*="st-key-democard-"]:has(button:focus-visible){outline:2px solid var(--accent);outline-offset:2px}
[class*="st-key-democard-"] > div:has(.stButton){position:absolute;inset:0;z-index:2;margin:0;width:100% !important;height:100% !important}
[class*="st-key-democard-"] .stButton, [class*="st-key-democard-"] .stButton > div,
[class*="st-key-democard-"] .stButton button{width:100% !important;height:100% !important;opacity:0;cursor:pointer}
.pick{display:flex;align-items:center;gap:12px}
.pick > div:nth-child(2){min-width:0}
.pick b{display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--ink);font-weight:700;font-size:0.92rem;line-height:1.3}
.pick span{display:block;color:var(--muted);font-size:0.8rem;margin-top:2px}
/* Streamlit pulls every text block up by 1rem; HTML blocks (a div inside) keep their real height */
[data-testid="stMarkdownContainer"]:has(> div){margin-bottom:0 !important}
.pick .go{margin-left:auto;flex:none;width:30px;height:30px;border-radius:50%;background:var(--mint);color:var(--accent);
          display:flex;align-items:center;justify-content:center;transition:background .15s, color .15s, transform .15s}
[class*="st-key-democard-"]:hover .go{background:var(--btn);color:#FFFFFF;transform:translateX(3px)}
.avatar.sm{width:40px;height:40px;border-width:2px;box-shadow:none}
/* validation page */
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:12px;margin:4px 0 0 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px 16px}
.kpi b{display:block;font-family:'Fraunces', Georgia, serif;font-size:1.75rem;font-weight:600;color:var(--accent-ink);line-height:1.1}
.kpi span{display:block;font-size:0.83rem;color:var(--text);margin-top:5px;line-height:1.35}
.kpi small{display:block;font-size:0.72rem;color:var(--faint);margin-top:6px}
table.vt{width:100%;border-collapse:separate;border-spacing:0;background:var(--card);border:1px solid var(--line);
         border-radius:14px;overflow:hidden;font-size:0.88rem;table-layout:fixed}
.vt th{text-align:left;font-size:0.68rem;font-weight:700;letter-spacing:0.07em;text-transform:uppercase;color:var(--muted);
       background:var(--soft);padding:10px 16px;border-bottom:1px solid var(--line)}
.vt th:first-child{width:32%}.vt th:last-child{width:18%}
.vt td{padding:10px 16px;border-bottom:1px solid var(--line);vertical-align:middle;color:var(--text)}
.vt tr:last-child td{border-bottom:none}
.vt td:first-child{font-weight:600;color:var(--ink)}
.vt tr.grp td{background:var(--page);font-size:0.68rem;font-weight:700;letter-spacing:0.07em;text-transform:uppercase;
              color:var(--muted);padding:7px 16px}
.ci{display:flex;align-items:baseline;gap:8px;white-space:nowrap}
.ci b{font-weight:700;color:var(--ink);font-size:0.95rem}
.ci span{font-size:0.74rem;color:var(--faint)}
.cibar{position:relative;height:5px;border-radius:3px;background:var(--soft);margin-top:6px;max-width:150px}
.cibar i{position:absolute;top:0;bottom:0;background:var(--mint-2);border-radius:3px}
.cibar em{position:absolute;top:-2.5px;width:10px;height:10px;border-radius:50%;background:var(--accent);margin-left:-5px;
          border:2px solid #FFFFFF;box-sizing:border-box}
.weak{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px}
.weak > div{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--mint-2);border-radius:12px;
          padding:12px 15px;font-size:0.84rem;color:var(--text);line-height:1.45}
.weak > div > b{display:block;color:var(--ink);font-size:0.9rem;margin-bottom:3px}
.case b{display:block;color:var(--ink);font-size:0.95rem;font-weight:700;line-height:1.3;margin:8px 0 2px 0}
.case .small a{color:var(--accent-ink)}
.vd{display:inline-block;border-radius:999px;padding:1px 10px;font-size:0.72rem;font-weight:700;background:#FBF1DC;color:#8A6514}
.vd.ok{background:#E5F2E9;color:#2F6B45}.vd.bad{background:#FADCD9;color:#8E2A25}
.how2{grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}
.lv{display:flex;align-items:baseline;gap:4px;margin:3px 0}
.lv .tag{flex:none}.lv span{font-size:0.8rem}
/* equal-height cards in a row: the card's wrapper fills its column */
[data-testid="stLayoutWrapper"]:has(> [class*="st-key-card-case-"]){flex:1 1 auto}
[class*="st-key-card-case-"] > div:last-child{margin-top:auto}
.ranks{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;margin-top:10px}
.ranks div{background:var(--page);border-radius:8px;padding:5px 8px;text-align:center}
.ranks span{display:block;font-size:0.66rem;color:var(--muted);white-space:nowrap}
.ranks b{display:block;font-size:0.9rem;color:var(--ink);margin:0}
@media (max-width:900px){.flow{grid-template-columns:1fr}.flow .arrow{transform:rotate(90deg);height:28px}}

/* while the page reruns, keep the previous elements steady instead of fading them in and out */
[data-stale="true"]{opacity:1 !important;transition:none !important}

/* page parts */
[class*="st-key-card"]{background:var(--card);border-radius:16px !important;border-color:var(--line) !important;
      box-shadow:0 1px 3px rgba(90,35,30,0.05)}
.lede{color:var(--muted);font-size:0.98rem;line-height:1.55;margin:0 0 20px 0;max-width:760px}
.eyebrow{font-size:0.7rem;font-weight:700;letter-spacing:0.08em;text-transform:uppercase;color:var(--muted);margin:0 0 6px 0}
.sect{font-weight:700;color:var(--ink);font-size:1rem;margin:18px 0 8px 0}
.sub{font-weight:700;color:var(--ink);font-size:0.92rem;margin:14px 0 4px 0}
.st-key-findbox{gap:0.15rem}.st-key-findbox [data-testid="stHorizontalBlock"]{padding:1px 4px;border-radius:8px}
.st-key-findbox [data-testid="stHorizontalBlock"]:hover{background:var(--soft)}
.st-key-findbox [data-testid="stMarkdownContainer"]{margin-bottom:0 !important}
.st-key-findbox [data-testid="stMarkdownContainer"] p{margin:0 !important;font-size:0.9rem;line-height:1.9rem}
.st-key-findbox [data-testid="stColumn"]{align-self:center}
.st-key-findbox .stButton button{min-height:1.9rem;padding:0 10px;font-size:0.82rem}
.stephd{display:flex;gap:10px;align-items:center;margin:22px 0 2px 0}.stephd i{font-style:normal;width:24px;height:24px;border-radius:50%;background:var(--ink);color:#fff;display:flex;align-items:center;justify-content:center;font-size:0.78rem;font-weight:700;flex:none}.stephd b{font-family:'Fraunces', Georgia, serif;font-size:1.12rem;font-weight:600;color:var(--ink)}
.sub .muted{font-weight:400}
.muted{color:var(--muted);font-size:0.86rem}
.small{font-size:0.8rem;color:var(--muted);line-height:1.5}
details.more{font-size:0.8rem;color:var(--muted);line-height:1.5;margin:2px 0 4px 0}
details.more summary{cursor:pointer;color:var(--text);list-style:none}
details.more summary::-webkit-details-marker{display:none}
details.more summary::after{content:' ›';}
details.more[open] summary::after{content:' ‹';}
.rule{height:1px;background:var(--line);margin:2px 0}
.tag{display:inline-flex;align-items:center;gap:6px;border-radius:999px;padding:1px 10px 1px 8px;font-size:0.74rem;
     font-weight:600;margin:2px 6px 2px 0;line-height:1.7;white-space:nowrap;background:var(--soft);color:var(--text)}
.tag i{width:7px;height:7px;border-radius:50%;display:inline-block;flex:none}
.tier{display:inline-flex;align-items:center;gap:8px;border-radius:10px;padding:3px 13px 3px 11px;font-size:1.15rem;
      font-weight:800;border:1px solid}
.tier i{width:9px;height:9px;border-radius:50%;display:inline-block}
.chips{margin:2px 0 6px 0}
.chip{display:inline-block;border-radius:8px;padding:2px 10px;margin:4px 5px 0 0;font-size:0.8rem;background:var(--card);
      border:1px solid var(--line);color:var(--text)}
.chip.no{color:var(--faint);text-decoration:line-through}
.chip.more{background:transparent;border-style:dashed;color:var(--muted)}
.chip.key{border-color:var(--mint-2);background:var(--mint);color:var(--accent-ink);font-weight:700}
.chip.img{border-style:dashed}
.chip.img::after{content:" · image";color:var(--faint);font-size:0.72rem}
.stepn{display:inline-flex;width:20px;height:20px;border-radius:50%;background:var(--mint);color:var(--accent-ink);
       font-size:0.72rem;font-weight:700;align-items:center;justify-content:center;margin-right:6px;flex:none}
.ns .who{color:var(--text);font-size:0.78rem}
.pt{display:flex;align-items:center;gap:16px}
.avatar{width:64px;height:64px;border-radius:50%;flex:none;background:var(--mint);border:3px solid #FFFFFF;
        box-shadow:0 2px 6px rgba(90,35,30,0.12);display:flex;align-items:center;justify-content:center;overflow:hidden}
.pt h2{font-family:'Fraunces', Georgia, serif;font-size:1.7rem;margin:0;padding:0 !important;color:var(--ink);font-weight:600}
.answer{background:var(--mint);border:1px solid var(--mint-2);border-radius:14px;padding:14px 18px;margin:6px 0 14px 0;
        font-size:1rem;line-height:1.55;color:var(--ink)}
.answer b{font-weight:700}

/* verdict banner */
.verdict{display:grid;grid-template-columns:1fr 1fr 1.5fr;background:var(--card);border:1px solid var(--line);
         border-radius:16px;box-shadow:0 1px 3px rgba(90,35,30,0.05);overflow:hidden;margin:4px 0 18px 0}
.verdict > div{padding:18px 20px;border-left:1px solid var(--line)}
.verdict > div:first-child{border-left:none}
.verdict .v{font-size:1.06rem;font-weight:700;color:var(--ink);line-height:1.3}
.verdict .big.band{font-size:1.5rem}.verdict .big{font-family:'Fraunces', Georgia, serif;font-size:2.2rem;font-weight:600;line-height:1.05;color:var(--ink);
              font-variant-numeric:tabular-nums}
.verdict .why{font-size:0.84rem;color:var(--text);margin:10px 0 0 0;line-height:1.45}
.meter{height:6px;background:var(--soft);border-radius:3px;overflow:hidden;margin:12px 0 5px 0}
.meter > div{height:100%;border-radius:3px}
@media (max-width:1000px){.verdict{grid-template-columns:1fr}.verdict > div{border-left:none}}

/* diseases */
.hero .row{display:flex;justify-content:space-between;align-items:flex-start;gap:16px}
.hero .hname{font-family:'Fraunces', Georgia, serif;font-size:1.5rem;font-weight:600;color:var(--ink);line-height:1.2;margin:2px 0 6px 0}
.hero .num{text-align:right;flex:none}
.hero .row>div:first-child{flex:1;min-width:0}
.hero .tag{white-space:normal;line-height:1.4;padding:3px 10px 3px 8px;align-items:flex-start}
.hero .tag i{margin-top:5px}
.hero .num b{display:block;white-space:nowrap;font-family:'Fraunces', Georgia, serif;font-size:2rem;font-weight:600;line-height:1;color:var(--accent-ink)}
.hero .num span{color:var(--muted);font-size:0.74rem}
.bar{height:6px;background:var(--soft);border-radius:3px;overflow:hidden;margin:10px 0}
.bar > div{height:100%;background:var(--accent);border-radius:3px}
.ratio{color:var(--muted);font-size:0.82rem;font-weight:500}
.notes{color:var(--muted);font-size:0.86rem;line-height:1.8;margin:8px 0 10px 0}
.notes b{color:var(--ink);font-weight:600}
.cmp{line-height:1.65;margin:4px 0 8px 0;font-size:0.9rem}
.rejected{opacity:0.45}
.synrow{padding:10px 0;border-bottom:1px solid var(--line);font-size:0.9rem;line-height:1.5}
.crit{padding:12px 0;border-bottom:1px solid var(--line);font-size:0.9rem;line-height:1.5}
.crit ul{margin:4px 0 0 0;padding-left:20px}
.how{color:var(--muted);font-size:0.84rem;line-height:1.6;margin:14px 0 0 0}
.ns{padding:8px 0;border-bottom:1px solid var(--line)}
.ns:last-child{border-bottom:none}
.ns b{display:block;font-weight:700;color:var(--ink);font-size:0.9rem;line-height:1.35}
.ns span{display:block;font-size:0.8rem;color:var(--muted);line-height:1.45;margin-top:2px}
.ns span.stepn{display:inline-flex;margin:0 8px 0 0;vertical-align:1px}
.doc{font-family:ui-monospace,Menlo,monospace;font-size:0.84rem;line-height:1.65;white-space:pre-wrap;
     background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;color:var(--ink)}
.doc mark{background:#FEF0C7;color:var(--ink);padding:0 2px;border-radius:3px;outline:2px solid #FDB022}

/* streamlit widgets */
.stTextArea textarea{background:#FFFFFF !important;font-size:0.95rem !important;line-height:1.7 !important;
      color:var(--ink) !important;padding:16px 18px !important}
.stTextArea [data-baseweb="textarea"]{border-radius:14px !important;border:1px solid var(--mint-2) !important;background:#FFFFFF !important}
[data-testid="stTabs"] [role="tab"]{font-weight:600;font-size:0.92rem}
[data-testid="stTabs"] [role="tabpanel"]{padding-top:14px}
[data-testid="stExpander"] details{background:var(--card);border-radius:12px;border-color:var(--line)}
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button, .stLinkButton a{border-radius:10px;font-weight:600}
.stButton button p, .stDownloadButton button p, [data-testid="stFormSubmitButton"] button p, .stLinkButton a p,
[data-testid="stPopoverButton"] p{font-weight:700 !important}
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
    try:
        download(DATA, missing_only=True, log=lambda *a: None)
    except OSError as err:
        # the first start fetches HPO and Phenopacket Store from GitHub; say so instead of showing a stack trace
        st.error("Could not download the knowledge base (HPO and Phenopacket Store) from GitHub, so the app cannot "
                 f"start. Reload the page in a minute. Details: {err}")
        st.stop()
    e = Engine(DATA / "kb", DATA / "phenopacket-store", log=lambda *a: None)
    # The knowledge base is millions of long-lived objects. Move them out of the garbage collector's reach, so a
    # collection does not scan them all and freeze the server for half a second (see runner.postScriptGC).
    gc.collect()
    gc.freeze()
    return e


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


def words(text: str) -> list[str]:
    """Lower-case words without accents: 'Café-au-lait macules' -> ['cafe', 'au', 'lait', 'macules']."""
    t = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9]+", t)


@st.cache_resource(show_spinner=False)
def finding_index(_release: str) -> list[tuple]:
    """(name, id, words of the name, (synonym, its words) for each synonym, lay terms included) for every finding,
    in alphabetical order."""
    ont = engine().ont
    if note_reader():                   # the note reader's copy of HPO also keeps related and lay synonyms
        from onco.reader import extractor
        ont = extractor(str(DATA / "kb" / "hp.obo")).ont
    term = lambda t: ont.terms.get(t)
    syn = lambda t: [(x, words(x)) for x in dict.fromkeys(list(getattr(term(t), "synonyms", []))
                                                          + [x for x, _ in getattr(term(t), "extra_synonyms", [])])]
    return sorted(((n, t, words(n), syn(t)) for n, t in hpo_terms(_release).items()), key=lambda x: x[0].lower())


@st.cache_data(max_entries=256, show_spinner=False)
def search_findings(query: str, _release: str) -> list[dict]:
    """Findings where every word typed starts a word of the name (or of a synonym): 'thyr carc' finds Medullary thyroid
    carcinoma. Names that start with the first word typed come first, then the other name matches, then matches by
    synonym only; each group in alphabetical order."""
    q = words(query)
    if not q:
        return []
    fits = lambda ws: all(any(w.startswith(x) for w in ws) for x in q)
    groups = ([], [], [])
    for name, t, nw, syns in finding_index(_release):
        if fits(nw):
            groups[0 if nw and nw[0].startswith(q[0]) else 1].append({"name": name, "id": t, "via": ""})
        else:
            via = next((x for x, ws in syns if fits(ws)), None)
            if via is not None:
                groups[2].append({"name": name, "id": t, "via": via})
    return groups[0] + groups[1] + groups[2]


FIND_MAX = 150                          # rows in the search box: more would slow the page


def add_finding(name: str, status: str):
    """Button callback: add a finding as present or absent (moving it out of the other list) and select it."""
    f = ss.form
    other = "absent" if status == "present" else "present"
    f[other] = [n for n in f[other] if n != name]
    if name not in f[status]:
        f[status] = f[status] + [name]
    f["dropped"] = [t for t in f["dropped"] if t != hpo_terms(HPO_RELEASE).get(name)]
    ss["find-q"] = ""


@st.cache_data(show_spinner=False)
def gene_names(_release: str) -> list[str]:
    return sorted(engine().r.db.gene_diseases)


@st.cache_data(show_spinner=False)
def evaluation() -> dict:
    return load_json(ROOT / "results/evaluation.json", {})


def pct(p):
    return "<1%" if 0 < p < 0.005 else f"{p:.0%}"


# the model's numbers are not calibrated on clinic patients, so the headline shows a band and the number stays in the
# details (an uncalibrated percentage reads as a probability)
def lead_band(p, nxt):
    r = p / nxt if nxt else float("inf")
    return "Clear lead" if r >= 10 else "Ahead" if r >= 2 else "Close call"


def share_band(share):
    return "High" if share >= 0.85 else "Moderate" if share >= 0.5 else "Low"


def yield_band(ratio):
    return "Much higher" if ratio >= 3 else "Higher" if ratio >= 1.5 else "About average" if ratio >= 0.67 else "Lower"


def go(page):
    if page == "clinical":
        ss.pop("findings-list", None)
    ss.page = page
    st.rerun()


def fresh() -> dict:
    """State for an empty record: going back to the patient step starts over, as "Start a new patient" does."""
    return {"form": {k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict) else v)
                     for k, v in FORM.items()}, "assessment": None, "spec": None, "gene_demo": None}


def nav(page, **state):
    """Button callback: runs before the script, so the next page is drawn in one pass instead of two."""
    if "assessment" in state and state["assessment"] is None:
        drop_session_uploads()          # a new patient: the last patient's images go
    for k, v in state.items():
        ss[k] = v
    if page == "clinical":
        ss.pop("findings-list", None)   # the findings list starts at its default, closed unless it is the only input
    ss.page = page


def load_json(p, default):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def number(s):
    m = re.match(r"[\d.]+", str(s))
    return float(m.group()) if m else None


def form_from_case(c, example=""):
    by_id = {v: k for k, v in hpo_terms(HPO_RELEASE).items()}
    terms = c.get("hpo_terms", [])
    pick = lambda st_: [by_id[t["id"]] for t in terms if t.get("status", "present") == st_ and t["id"] in by_id]
    return dict(FORM, example=example, case_id=c.get("case_id", ""), age=c.get("age"), sex=c.get("sex") or "unknown",
             note=c.get("note_text", ""), genes=", ".join(c.get("genes", [])), present=pick("present"), absent=pick("absent"),
             other_terms=[t for t in terms if t.get("status", "present") not in ("present", "absent") or t["id"] not in by_id],
             family=[dict(x) for x in c.get("family_history", [])], images=example_images(c, example))


SECTION_OF = [("scan", r"\b(ct|mri?|pet|ultraso\w*|x-?ray|radiograph\w*|mammo\w*|scan)\b"),
              ("pathology", r"histo\w*|patholog\w*|h&e|immunohisto\w*|biops\w*|cytolog\w*"),
              ("blood", r"smear|marrow|blood film"), ("endoscopy", r"\w*scop\w*"), ("eye", r"fundus|retina|slit|oct\b")]


def example_images(c, example) -> dict:
    """A published example's figures, in the section their modality names (else skin and body photographs)."""
    out = {}
    for x in c.get("images") or []:
        sec = x.get("section") or next((k for k, rx in SECTION_OF if re.search(rx, str(x.get("modality") or ""), re.I)),
                                       "skin")
        path = (ROOT / Path(example).parent / x["path"]) if example else Path(x["path"])
        if path.exists():
            out.setdefault(sec, []).append({"path": str(path), "name": path.name, "when": "current", "date": "",
                                            "modality": x.get("modality") if x.get("modality") not in (None, "Other")
                                            else onco_images.SECTIONS[sec]["modalities"][0]})
    return out


def fill_form(c, example=""):
    ss.form.update(form_from_case(c, example))


def build_case(spec: dict):
    e = engine()
    present, absent, family, quotes, read = list(spec["present"]), list(spec["absent"]), list(spec["family_terms"]), {}, False
    words = {}
    if spec["note"].strip() and note_reader():
        from onco.reader import case_from_text
        got = case_from_text(spec["note"], obo=str(DATA / "kb" / "hp.obo"))
        present += got.present
        absent += got.absent
        family += [t for x in got.meta["relatives"] if not x["relative"] for t in x["terms"]]
        quotes, words, read = got.meta["quotes"], got.meta.get("words", {}), True
    named = [] if spec["family"] else relatives_from_text(spec["note"])
    for x in spec.get("tests", []):
        if x["result"] == "positive":
            present += x["terms"][:1]
        else:
            absent += [t for t in x["terms"] if t not in present]
    # image findings (onco.images): added unless the note or the lists say the opposite, and weighted by their
    # section's reliability when nothing else reports them
    told_p, told_a, img_rel = set(present), set(absent), {}
    for sec in spec.get("images") or []:
        for t in sec["present"]:
            if t not in told_a:
                present.append(t)
                img_rel[t] = max(img_rel.get(t, 0.0), sec["reliability"])
        for t in sec["absent"]:
            if t not in told_p:
                absent.append(t)
                img_rel[t] = max(img_rel.get(t, 0.0), sec["reliability"])
        quotes = {**sec["quotes"], **quotes}
    # germline and tumour results (onco.followup)
    causal, negative, _rows = onco_fu.gene_effects(spec.get("gene_results") or [])
    genes = list(dict.fromkeys(list(spec["genes"]) + causal))
    tumour_lines = [x["sentence"] for x in spec.get("tumour_results") or []
                    if x["kind"] == "abnormal" or x["test"] in ("mlh1_methylation", "braf")]
    if tumour_lines:
        # the tumour result reader weighs a result by the tumour type it finds in the text: name the recorded tumours
        neo = e.ont.descendants("HP:0002664")
        kinds = [e.ont.name(t) for t in dict.fromkeys(present) if t in neo and t not in set(spec["dropped"])]
        if kinds:
            tumour_lines.insert(0, "Tumours recorded: " + ", ".join(kinds) + ".")
    notes = "\n".join([spec["note"]] + tumour_lines)
    drop = set(spec["dropped"])
    keep = lambda xs: [t for t in dict.fromkeys(xs) if t not in drop]
    prof = {"id": spec["case_id"], "age": str(spec["age"] or ""), "sex": spec["sex"], "present": keep(present),
            "absent": [t for t in keep(absent) if t not in present], "genes": genes, "truth": spec["truth"],
            "papers": spec["papers"], "family_history": spec["family"], "notes": notes}
    c = from_profile({k: v for k, v in prof.items() if v not in ("", None)}, e.ont, spec["case_id"])
    # the record says both "X" and "no X": counted as present, and the page says so
    c.meta["conflicts"] = [t for t in keep(absent) if t in present]
    c.meta["reliability"] = {t: p for t, p in img_rel.items() if t not in told_p | told_a}
    c.meta["genes_negative"] = [g for g in negative if g not in genes]
    c.meta["words"] = words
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
        for line in f.read_text(encoding="utf-8").splitlines():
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


@st.cache_data(show_spinner=False, max_entries=64)
def analyse(spec_json: str) -> dict:
    spec, e = json.loads(spec_json), engine()
    c, quotes, read, named, fam, drop = build_case(spec)
    conflicts = [e.ont.name(t) for t in c.meta.pop("conflicts", [])]
    a = e.assess(c)
    a["tests_entered"] = spec.get("tests", [])
    a["images"] = spec.get("images") or []
    a["images_note"] = spec.get("images_note", "")
    try:
        from onco.tests_next import _workup
        got = _workup()
    except (Exception, SystemExit):
        got = None
    onco_fu.annotate(a, spec, got[1] if got else None)
    a["read"] = {"note_read": read, "reader": note_reader(), "quotes": quotes, "words": c.meta.get("words") or {},
                 "dropped": sorted(drop), "named": named, "conflicts": conflicts,
                 "family_terms": [{"id": t, "term": e.ont.name(t)} for t in fam]}
    a["summary"] = summary(a)
    return a


def spec_from_form(dropped=None, genes=None, f=None):
    f, names = f or ss.form, hpo_terms(HPO_RELEASE)
    dropped = f.get("dropped", []) if dropped is None else dropped
    ex = load_json(ROOT / f["example"], {}) if f["example"] else {}
    return {"case_id": f["case_id"], "age": f["age"], "sex": f["sex"] if f["sex"] in ("female", "male") else "",
            "note": f["note"], "present": [names[n] for n in f["present"]], "absent": [names[n] for n in f["absent"]],
            "family_terms": [t["id"] for t in f["other_terms"] if t.get("status") == "family"],
            "genes": genes if genes is not None else [g.strip().upper() for g in f["genes"].split(",") if g.strip()],
            "family": [{"relative": r.get("relative") or "", "cancer": r["cancer"], "age": r.get("age")} for r in f["family"]],
            "truth": ex.get("truth", []), "papers": ex.get("source_pmids", []), "dropped": sorted(dropped),
            "images": [], "gene_results": [], "tumour_results": [], "tests": [],
            "reader": reader_version()}     # saved analyses are reused only with the same reader


@st.cache_resource(show_spinner=False)
def vision():
    """The image model (onco.images.vision_model), or None when none is set up here."""
    return onco_images.vision_model()


UPLOAD_HOURS = 2


def purge_uploads(max_hours=UPLOAD_HOURS):
    """Delete image folders of sessions older than max_hours: uploads are kept for a session only."""
    try:
        for d in UPLOADS.iterdir():
            if d.is_dir() and time.time() - d.stat().st_mtime > max_hours * 3600:
                shutil.rmtree(d, ignore_errors=True)
    except OSError:
        pass


def session_folder() -> Path:
    purge_uploads()
    folder = UPLOADS / ss.setdefault("sid", hashlib.sha1(f"{time.time()}{os.getpid()}".encode()).hexdigest()[:12])
    folder.mkdir(parents=True, exist_ok=True)
    os.utime(folder)                    # in use: keep it for another UPLOAD_HOURS
    return folder


def drop_session_uploads():
    if ss.get("sid"):
        shutil.rmtree(UPLOADS / ss["sid"], ignore_errors=True)


def save_upload(up, section, when, date=None) -> dict:
    """Write an uploaded image to this session's folder; the file name is its content hash, so a second upload of the
    same image is the same file."""
    data = up.getvalue()
    folder = session_folder()
    path = folder / f"{section}-{hashlib.sha1(data).hexdigest()[:16]}{Path(up.name).suffix.lower() or '.png'}"
    if not path.exists():
        path.write_bytes(data)
    return {"path": str(path), "name": up.name, "when": when, "date": str(date) if date else ""}


def thumbnails(images, width=150):
    """Small previews of saved images (path, when); images that are gone from the server are skipped."""
    shown = [x for x in images if Path(x["path"]).exists()]
    if shown:
        cols = st.columns(min(len(shown), 6))
        for i, x in enumerate(shown):
            try:
                cols[i % len(cols)].image(x["path"], width=width, caption="prior" if x.get("when") == "prior" else None)
            except Exception:                   # an unreadable file: the image is still kept and described
                cols[i % len(cols)].caption(Path(x["path"]).name)


def describe_images(f, first) -> tuple[list[dict], str]:
    """Describe each image section with its own prompt and the checklist of the leading syndromes of the first
    analysis (onco.images). Returns the sections' findings for the spec, and a note when the images were not
    described."""
    secs = [k for k in onco_images.SECTIONS if f["images"].get(k)]
    if not secs:
        return [], ""
    llm = vision()
    if llm is None:
        return [], ("No image model is set up on this server (VISION_MODEL for a model on this computer, or "
                    "GEMINI_API_KEY in the public demo), so the images were kept but not described.")
    from onco.reader import extractor
    ext = extractor(str(DATA / "kb" / "hp.obo"))
    leading = [m["id"] for s_ in (first.get("syndromes") or [])[:4] for m in s_["members"][:3]]
    known = [t["id"] for t in first["present"] + first["absent"]]
    out, failed = [], []
    for sec in secs:
        region = next((x.get("location") for x in f["images"][sec] if x.get("location")), "")
        imgs = [dict(x, modality=x.get("modality") or "") for x in f["images"][sec]]
        try:
            items = onco_images.checklist(engine().r, sec, leading, known, region=region)
            # the published examples' own figures need no check of what kind of image they are (one request less)
            ours = all(Path(x["path"]).resolve().is_relative_to((ROOT / "examples").resolve()) for x in imgs)
            res = onco_images.describe(llm, sec, imgs, f["age"], f["sex"] if f["sex"] in ("female", "male") else "",
                                       f["note"], items, check_kind=False if ours else None)
        except Exception:                       # one section's failure leaves the ranking without its images
            traceback.print_exc()
            failed.append(f"{onco_images.SECTIONS[sec]['title'].lower()} (an error on this server)")
            continue
        if res.error:
            failed.append(f"{onco_images.SECTIONS[sec]['title'].lower()} ({res.error})")
        pres, absn, quotes = onco_images.findings(res, lambda t: ext.findings(t, source="image"), engine().ont, region)
        out.append({"section": sec, "title": onco_images.SECTIONS[sec]["title"], "present": pres, "absent": absn,
                    "quotes": quotes, "text": res.text, "changes": res.changes, "model": res.model, "error": res.error,
                    "n_images": len(imgs), "n_prior": sum(x.get("when") == "prior" for x in imgs),
                    "paths": [{"path": x["path"], "when": x.get("when") or "current"} for x in imgs],
                    "checklist": [{"id": x["id"], "name": x["name"], "answer": res.checklist.get(x["id"], "not answered")}
                                  for x in res.asked],
                    "reliability": onco_images.RELIABILITY[sec], "measured": sec in onco_images.MEASURED,
                    "agree": list(res.agree), "region": region,
                    "dropped": [engine().ont.name(t) for t in res.dropped]})
    return out, ("The images were not described for " + "; ".join(failed) + ". The ranking uses the note and the "
                 "findings only." if failed else "")


def run(spec, wait="Updating the diagnosis…", at_least=0.0):
    """Analyse spec and store the result, with a spinner while it runs. at_least keeps the spinner up for that many
    seconds, so a result that comes straight from the cache still shows that something happened."""
    try:
        t0 = time.perf_counter()
        with st.spinner(wait):
            ss.assessment = analyse(json.dumps(spec, sort_keys=True))
            time.sleep(max(0.0, at_least - (time.perf_counter() - t0)))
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


@st.cache_resource(show_spinner=False)
def warm_up():
    """Once per server: load the knowledge base and analyse the published examples in the background, so the first
    visitor does not wait for them on the first click."""
    def work():
        try:
            engine(), note_reader(), gene_names(HPO_RELEASE)
            for ex in ONCOLOGY_EXAMPLES:
                analyse(json.dumps(spec_from_form(f=form_from_case(load_json(ROOT / ex, {}), ex)), sort_keys=True))
            # then the 'Add <gene>: pathogenic' demos, the same spec plus the gene row the button adds
            for ex, gene in GENE_DEMO.items():
                spec = spec_from_form(f=form_from_case(load_json(ROOT / ex, {}), ex))
                analyse(json.dumps(dict(spec, gene_results=(spec.get("gene_results") or []) + [gene_row(gene)]),
                                   sort_keys=True))
        except Exception:
            pass
    threading.Thread(target=work, name="hoofbeats-warm-up", daemon=True).start()
    return True


def tag(label, tone, cls="tag", title=""):
    """A neutral label with a coloured dot; the referral tiers alone get a tinted fill. title: shown on hover."""
    c = TONE[tone]
    tip = f" title='{html.escape(title, quote=True)}'" if title else ""
    if cls == "tier":
        fg, bg, border = c
        return f"<span class='tier'{tip} style='color:{fg};background:{bg};border-color:{border}'><i style='background:{fg}'></i>{html.escape(label)}</span>"
    return f"<span class='{cls}'{tip}><i style='background:{c[0]}'></i>{html.escape(label)}</span>"


def card(key):
    try:
        return st.container(border=True, key=f"card-{key}")
    except TypeError:
        return st.container(border=True)


STEPS = [("patient", "Patient", "Choose or enter"), ("clinical", "Findings", "Note and family"),
         ("results", "Diagnosis", "Referral and genes")]


def stepper(active):
    with st.sidebar:
        st.markdown(f"<div class='brand'><span class='mark'></span><div><b>Hoofbeats Oncology{ribbon(20)}</b>"
                    "<span>Cancer predisposition screening</span></div></div>", unsafe_allow_html=True)
        order = [s[0] for s in STEPS]
        idx = order.index(active) if active in order else -1
        st.markdown("<div class='navlbl'>Case</div>", unsafe_allow_html=True)
        # each step is a link once it can be opened: the patient page always, findings once there is a patient,
        # the diagnosis once there are results (an invisible button over the step, as on the example cards)
        reach = {"patient": True, "clinical": bool(ss.form["case_id"]), "results": bool(ss.get("assessment"))}
        steps = st.container(key="navsteps")
        for i, (k, b, c) in enumerate(STEPS):
            state = "on" if i == idx else "done" if i < idx else ""
            link = reach[k] and i != idx
            with steps, st.container(key=f"nav-{k}"):
                st.markdown(f"<div class='nv {state}{' link' if link else ''}'><i>{'✓' if i < idx else i + 1}</i>"
                            f"<div><b>{b}</b><small>{c}</small></div></div>", unsafe_allow_html=True)
                if link:
                    st.button(b, key=f"goto-{k}", on_click=nav, args=(k,), kwargs=fresh() if k == "patient" else {})
        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)
        st.markdown("<div class='navlbl'>About</div>", unsafe_allow_html=True)
        if active != "validation":
            st.button("How well does it work?", key="side-validation", width="stretch", on_click=nav,
                      args=("validation",), kwargs={"back_to": active if active in order else
                                                    "results" if ss.get("assessment") else "patient"})
        if PUBLIC_DEMO:
            st.warning("Public demo. Do not enter real patient information: anything typed here is processed on a "
                       "shared cloud server. Use the examples or published cases.")
        st.markdown("<div class='sidenote'>Decision support only, validated on published case reports. "
                    "Images you upload are kept only for your session (deleted within "
                    f"{UPLOAD_HOURS} hours); nothing else you enter is saved.</div>", unsafe_allow_html=True)


RIBBON_SVG = re.sub(r"<!--.*?-->\s*", "", (ROOT / "assets/ribbon.svg").read_text(encoding="utf-8"), flags=re.S)


def asset_svg(name, size):
    svg = re.sub(r"<!--.*?-->\s*", "", (ROOT / "assets" / name).read_text(encoding="utf-8"), flags=re.S)
    return svg.replace("<svg ", f'<svg width="{size}" height="{size}" ', 1)


def ribbon(size):
    return RIBBON_SVG.replace("<svg ", f'<svg width="{size}" height="{size}" ', 1)


ICONS = {"doc": '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/><path d="M14 3v5h5"/>'
                '<path d="M9 13h6M9 17h4"/>',
         "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
         "check": '<circle cx="12" cy="12" r="9"/><path d="m8 12 3 3 5-6"/>',
         "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>'}


def icon(name, size=20, stroke=1.9):
    return (f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" fill="none" stroke="currentColor" '
            f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


FLOW_HTML = "<div class='flow'>" + f"<div class='arrow'>{icon('arrow', 22)}</div>".join(
    f"<div class='st3'><div class='ic'>{icon(k)}</div><div><small>Step {n}</small><b>{t}</b><span>{d}</span></div></div>"
    for n, (k, t, d) in enumerate([("doc", "Describe", "Paste the note and family history"),
                                   ("search", "Analyse", "Guidelines checked, diseases ranked"),
                                   ("check", "Decide", "Refer or not, genes to test, evidence")], 1)) + "</div>"
# Card text for the published patients: a short title, and sex and age as reported in the source phenopacket.
EXAMPLE_CARDS = {"examples/published/li_fraumeni.json": ("Cancers before age 40", "female", 28),
                 "examples/published/carney_complex.json": ("Heart tumour, hormones", "male", 23),
                 "examples/published/men2a.json": ("Thyroid, adrenal tumours", "female", 20),
                 "examples/published/men1.json": ("Three gland tumours", "female", 54),
                 "examples/published/peutz_jeghers.json": ("Lip freckles, gut polyps", "female", 20),
                 "examples/published/rhabdoid_predisposition.json": ("Brain and nerve tumours", None, 18)}
FIRST_EXAMPLE = next(iter(ONCOLOGY_EXAMPLES))


def open_example(ex):
    """Button callback: open a published example the way an EHR launch would, by reading its FHIR record
    (onco.ehr); the example file itself is the fallback."""
    base, get = ehr_source()
    try:
        case, info, errors = onco_ehr.import_case(base, onco_ehr.patient_id(ex), get)
        for e in errors:
            print(f"[ehr] skipped: {e}", file=sys.stderr)
        fill_from_ehr(case, info)
    except Exception as e:
        print(f"[ehr] {ex} read from its file instead: {e}", file=sys.stderr)
        fill_form(load_json(ROOT / ex, {}), example=ex)
        ss.pop("ehr_info", None)
    nav("clinical")


def ehr_source():
    """The FHIR base to read from and the function that fetches from it."""
    if EHR_BASE:
        from hoofbeats.fhir import fetch
        return EHR_BASE, fetch
    return onco_ehr.BUNDLED, onco_ehr.BundleServer(ROOT / "examples" / "fhir")


@st.cache_data(ttl=600, show_spinner=False)
def ehr_patients(base: str) -> list[dict]:
    try:
        return onco_ehr.patients(base, ehr_source()[1])
    except Exception as e:
        print(f"[ehr] patient list failed: {e}", file=sys.stderr)
        return []


def ehr_images(media: list[dict]) -> list[dict]:
    """FHIR Media as saved images: a file of this app when the url names one, else the image data, written to this
    session's folder."""
    out = []
    for m in media:
        path = ROOT / m["url"] if m.get("url") and not m["url"].startswith(("http:", "https:")) else None
        if not (path and path.resolve().is_relative_to(ROOT) and path.exists()):
            if not m.get("data"):
                continue
            data = base64.b64decode(m["data"])
            folder = session_folder()
            path = folder / f"ehr-{hashlib.sha1(data).hexdigest()[:16]}{'.png' if 'png' in m.get('contentType', '') else '.jpg'}"
            path.write_bytes(data)
        out.append({"path": str(path), "modality": m.get("modality") or "Other"})
    return out


def fill_from_ehr(case: dict, info: dict):
    """Put a case read over FHIR into the form; a published example keeps its paper, so leakage control still applies."""
    ex = info["example"] if info["example"] in ONCOLOGY_EXAMPLES else ""
    fill_form(dict(case, images=ehr_images(case.get("media") or [])))
    if ex:                              # the example's own ID, as when it was opened from its file
        ss.form.update(example=ex, case_id=load_json(ROOT / ex, {}).get("case_id") or ss.form["case_id"])
    ss.ehr_info = dict(info, case_id=ss.form["case_id"])


def open_ehr(pid: str):
    """Button callback: read one patient over FHIR and open the findings page."""
    base, get = ehr_source()
    try:
        case, info, errors = onco_ehr.import_case(base, pid, get)
    except Exception as e:
        print(f"[ehr] import failed: {e}", file=sys.stderr)
        ss.ehr_error = "Could not read this patient from the FHIR server. Try again."
        return
    for e in errors:
        print(f"[ehr] skipped: {e}", file=sys.stderr)
    fill_from_ehr(case, info)
    nav("clinical")


def ehr_section():
    if not EHR_BASE:                    # the example cards above already open through the bundled records
        return
    base = ehr_source()[0]
    people = ehr_patients(base)
    st.markdown("<div class='h2'>Open a patient from the EHR</div>", unsafe_allow_html=True)
    st.caption("The published patients above, held as FHIR R4 records (note, problem list, family history) and read "
               "with the same SMART on FHIR client used for an EHR launch. "
               + ("Server: " + base if EHR_BASE else "Here the records are bundled with the app, so no FHIR server is "
                  "needed; set EHR_FHIR_BASE to read them from one."))
    if ss.get("ehr_error"):
        st.error(ss.pop("ehr_error"))
    if not people:
        st.info("No patients found on the FHIR server.")
        return
    label = lambda p: p["label"] + "".join(f" · {x}" for x in (p.get("sex"), f"{p['age']} y" if p.get("age") is not None
                                                                else None) if x)
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    pick = c1.selectbox("Patient", people, format_func=label, key="ehr-pick")
    c2.button("Open from EHR →", key="ehr-open", width="stretch", on_click=open_ehr, args=(pick["id"],))


def smart_launch():
    """SMART on FHIR EHR launch (hoofbeats.fhir): the EHR opens the app with iss and launch, the app signs in with
    PKCE, reads the patient in context and opens the findings page."""
    from hoofbeats import fhir
    q, store = st.query_params.to_dict(), fhir.StateStore(ROOT / "results" / "smart_state")
    client_id = os.environ.get("SMART_CLIENT_ID") or os.environ.get("EPIC_CLIENT_ID")
    redirect = os.environ.get("SMART_REDIRECT_URI")
    if "iss" in q and "launch" in q:
        iss = q["iss"]
        if not (client_id and redirect):
            st.error("EHR launch is not set up on this server (SMART_CLIENT_ID and SMART_REDIRECT_URI).")
        elif not fhir.allowed_iss(iss):
            st.error("This server does not accept launches from that EHR (SMART_ALLOWED_ISS).")
        elif PUBLIC_DEMO and fhir.policy_for(iss) != "open":
            st.error("This public demo accepts launches from test sandboxes only, never from a real EHR.")
        else:
            try:
                conf = fhir.smart_config(iss)
                verifier, challenge = fhir.pkce()
                state = store.put({"iss": iss, "verifier": verifier, "token_endpoint": conf["token_endpoint"]})
                url = fhir.authorize_url(conf, client_id, redirect, os.environ.get("SMART_SCOPE", fhir.SCOPE_EHR),
                                         state, challenge, iss, q["launch"])
                st.info("Signing in with the EHR...")
                st.link_button("Continue to the EHR sign-in", url, type="primary")
            except Exception as e:
                print(f"[smart] launch failed: {e}", file=sys.stderr)
                st.error("Could not reach this EHR's sign-in. Launch the app again.")
        st.stop()
    if "state" in q and ("code" in q or "error" in q):
        saved = store.pop(q["state"])
        st.query_params.clear()
        if not saved:
            st.error("This sign-in has expired or was already used. Launch the app from the EHR again.")
            st.stop()
        if "error" in q:
            st.error(f"The EHR sign-in was not completed ({q.get('error_description') or q['error']}).")
            st.stop()
        try:
            tok = fhir.exchange_code({"token_endpoint": saved["token_endpoint"]}, q["code"], saved["verifier"],
                                     client_id, redirect, os.environ.get("SMART_CLIENT_SECRET"))
            if not tok.get("patient"):
                raise fhir.FhirError("no patient in the launch context")
            with st.spinner("Reading the patient's record from the EHR..."):
                case, info, errors = onco_ehr.import_case(saved["iss"], tok["patient"], fhir.fetch, tok["access_token"])
        except Exception as e:
            print(f"[smart] import failed: {e}", file=sys.stderr)
            st.error("Could not read this patient from the EHR. Launch the app again.")
            st.stop()
        for e in errors:
            print(f"[smart] skipped: {e}", file=sys.stderr)
        fill_from_ehr(case, info)
        ss.page = "clinical"


def page_patient():
    stepper("patient")
    f = ss.form
    left, right = st.columns([1.55, 1], gap="large", vertical_alignment="center")
    with left:
        st.markdown(f"<div class='hero-l'><span class='kicker'>{ribbon(16)} For clinicians · research demo</span>"
                    "<h1>Could this patient's cancer be inherited?</h1>"
                    "<p>Paste a clinical note. Get a referral decision, the likely syndrome and the genes to test.</p>"
                    "</div>", unsafe_allow_html=True)
    with right:
        st.markdown("<div class='preview'><div class='eyebrow'>Example answer</div>"
                    f"<div style='margin:4px 0 8px 0'>{tag('Refer', 'refer', 'tier')}</div>"
                    "<div class='row'><div><div class='k'>Best fit</div><div class='v'>Li-Fraumeni syndrome</div></div>"
                    "<div><div class='k'>Yield</div><div class='v'>23%</div></div>"
                    "<div><div class='k'>Test</div><div class='v'>TP53</div></div></div></div>",
                    unsafe_allow_html=True)
        st.button("Try this example →", key="hero-try", type="primary", width="stretch", on_click=open_example,
                  args=(FIRST_EXAMPLE,))

    st.markdown(FLOW_HTML, unsafe_allow_html=True)

    st.markdown("<div class='h2'>Try a published patient</div>", unsafe_allow_html=True)
    items = list(ONCOLOGY_EXAMPLES.items())
    for r in range(0, len(items), 3):
        cols = st.columns(3)
        for i, (col, (ex, label)) in enumerate(zip(cols, items[r:r + 3]), r):
            title, sex, age = EXAMPLE_CARDS.get(ex, (label, None, None))
            who = {"female": "Woman", "male": "Man"}.get(sex, "Patient") + (f", {age}" if age else "")
            face = {"female": "patient-female.svg", "male": "patient-male.svg"}.get(sex, "patient.svg")
            with col, st.container(key=f"democard-{i}"):
                st.markdown(f"<div class='pick'><div class='avatar sm'>{asset_svg(face, 27)}</div>"
                            f"<div><b>{html.escape(title)}</b><span>{who}</span></div>"
                            f"<div class='go'>{icon('arrow', 15, 2.6)}</div></div>", unsafe_allow_html=True)
                st.button(title, key=f"ex-{ex}", help=label, on_click=open_example, args=(ex,))

    st.markdown("<div class='h2'>Or create a patient record</div>", unsafe_allow_html=True)
    st.caption("Start a record, then add the clinical note and any images. Findings are read from the note for you to "
               "check." + (" This is a public demo: use a made-up name and no real patient details." if PUBLIC_DEMO else ""))
    with st.container(border=True, key="newrecord"), st.form("patient", border=False):
        own = not f["example"] and f["case_id"]
        c1, c2, c3, c4 = st.columns([1.5, 0.7, 0.8, 1.2], vertical_alignment="bottom")
        name = c1.text_input("Patient name", value=f["name"] if own else "", placeholder="e.g. Jane Doe",
                             help="Shown on these pages only: it is not used by the analysis and not saved.")
        age = c2.number_input("Age", min_value=0, max_value=120,
                              value=int(f["age"]) if own and f["age"] is not None else None, placeholder="e.g. 17")
        sexes = ["unknown", "female", "male", "other"]
        sex = c3.selectbox("Sex", sexes, index=sexes.index(f["sex"]) if own and f["sex"] in sexes else 0)
        setting = c4.text_input("Setting (optional)", value=f["setting"] if own else "", placeholder="e.g. genetics clinic")
        if st.form_submit_button("Create record →", type="primary"):
            if not name.strip():
                st.error("Please enter a name for the record.")
            else:
                same = own and name.strip() == f["name"]
                ss.form = dict(f if same else {k: (list(v) if isinstance(v, list) else dict(v) if isinstance(v, dict)
                                                   else v) for k, v in FORM.items()},
                               name=" ".join(name.split())[:80], age=age, sex=sex, setting=setting, example="",
                               case_id=f["case_id"] if same else "patient-" + hashlib.sha1(
                                   f"{name}{time.time()}".encode()).hexdigest()[:8])
                ss.pop("ehr_info", None)
                go("clinical")

    ehr_section()


def lead_genes(a):
    """The leading syndrome family's genes on the panel: the leading syndrome's own genes first (MEN1 before CDKN1B
    when MEN1 leads), each group by contribution to the expected yield."""
    syn = a.get("syndromes") or []
    by = ((a["flag"].get("yield") or {}).get("by_gene") or {})
    own = set(syn[0].get("top_genes") or []) if syn else set()
    genes = [g for g in (syn[0]["genes"] if syn else []) if g in a["panel"]]
    # a gene with a reported disease-causing variant comes first, whatever family leads on the findings
    causal = reported_causal(a)
    return causal + [g for g in sorted(genes, key=lambda g: (g not in own, -by.get(g, 0))) if g not in causal]


def reported_causal(a):
    """Genes with a pathogenic or likely pathogenic variant entered for this patient."""
    return list(dict.fromkeys(g for x in a.get("gene_rows") or [] if x.get("classification") in onco_fu.CAUSAL
                              for g in x.get("genes") or []))


def prior_changes(a):
    """New or growing lesions on a scan compared with its prior study, near the top: they change what to do next."""
    rows = [(sec["title"], x) for sec in a.get("images") or [] for x in sec.get("changes") or []
            if str(x.get("change") or "").lower() in ("new", "larger")]
    if rows:
        st.markdown("<div class='how'><b>Compared with the prior scan:</b> " + "; ".join(
            f"{html.escape(x['change'])}: {html.escape(x['lesion'])}" + (f" ({html.escape(x['details'])})" if x.get("details") else "")
            for _t, x in rows) + ". From the image model, growth called at RECIST 1.1's 20% and 5 mm; confirm on the "
            "radiology report.</div>", unsafe_allow_html=True)


def syndrome_name(s):
    """A syndrome's display name for the answer sentence: a bare cancer name ('Breast cancer', an OMIM susceptibility
    entry) reads as the patient's cancer, so it becomes 'hereditary breast cancer'."""
    name = s.get("label") or s["name"]
    if (re.search(r"(cancer|carcinoma|tumou?r)$", name, re.I) and not re.search(r"syndrome|,| with |^(familial|hereditary)",
                                                                                 name, re.I)):
        return "hereditary " + name[:1].lower() + name[1:]
    return name


def answer_line(a):
    """One plain sentence that says what the page means, for someone seeing it for the first time."""
    fl = a["flag"]
    label, tone, note = tier_of(fl)
    met = criteria_met(fl)
    syn = a.get("syndromes") or []
    first = {"refer": "<b>Refer for germline genetic testing.</b> " + (f"{html.escape(met[0])} is met." if met else ""),
             "consider": "<b>Consider a genetics review.</b> No testing guideline is met, but the findings point to an "
                         "inherited cancer syndrome.",
             "low": "<b>Low chance of an inherited cancer syndrome</b> on these findings. This does not rule one out."}[tone]
    rest = ""
    if syn:
        genes = lead_genes(a)[:2]
        rest = (f" The best fit is <b>{html.escape(syndrome_name(syn[0]))}</b>"
                + (f", so test <b>{html.escape(', '.join(genes))}</b> first." if genes else "."))
        prob = {x["id"]: x.get("probability") or 0 for x in a.get("combined") or []}
        p0, p1 = (prob.get(syn[0]["id"]), prob.get(syn[1]["id"])) if len(syn) > 1 else (None, None)
        if p0 and p1 and p0 < 1.25 * p1:
            # a near tie: naming one family's genes 'first' would claim more than the ranking shows
            rest = (f" No one syndrome stands out: <b>{html.escape(syndrome_name(syn[0]))}</b> and "
                    f"<b>{html.escape(syndrome_name(syn[1]))}</b> are about as likely, so the panel "
                    "covers both.")
    top = (a.get("combined") or [None])[0]
    causal = reported_causal(a)
    if causal:
        # a reported variant changes the question from 'what to test' to 'what it fits and who else to test'
        conf = [x for x in a.get("followup_status") or [] if x.get("status") == "confirmed"]
        fits = [conf[0]["name"]] + list(conf[0].get("tied") or []) if conf else []
        rest = (f" A disease-causing <b>{html.escape(', '.join(causal))}</b> variant was reported"
                + (f"; it fits <b>{html.escape(fits[0])}</b>." if len(fits) == 1 else
                   "; it fits " + ", ".join(f"<b>{html.escape(n)}</b>" for n in fits[:-1])
                   + f" or <b>{html.escape(fits[-1])}</b>, which the laboratory report tells apart." if fits else ".")
                + " Next: genetic counselling and testing relatives for the same variant.")
    elif top and not top.get("cps"):
        # the leading diagnosis is not a cancer predisposition syndrome: say so instead of naming only syndromes
        rest = (f" The most likely diagnosis overall is <b>{html.escape(top['name'])}</b>, which is not a cancer "
                "predisposition syndrome; its evidence is below."
                + (f" Among cancer syndromes, the best fit is <b>{html.escape(syndrome_name(syn[0]))}"
                   "</b>." if syn else ""))
    st.markdown(f"<div class='answer'>{first}{rest}</div>", unsafe_allow_html=True)


def reader_version() -> str:
    try:
        from onco.reader import version
        return version()
    except Exception:
        return ""


@st.cache_data(max_entries=64, show_spinner=False)
def read_note(note: str, version: str = "") -> list[dict]:
    """version: the reader's (onco.reader.version), so a changed reader reads the note again."""
    from onco.reader import case_from_text
    c = case_from_text(note, obo=str(DATA / "kb" / "hp.obo"))
    name, q = engine().ont.name, c.meta["quotes"]
    by = [("present", c.present), ("absent", c.absent)]
    fam = [t for x in c.meta["relatives"] for t in x.get("terms", [])]
    out = [{"id": t, "status": st_, "name": name(t), "quote": q.get(f"{t}|{st_}", "")} for st_, ts in by for t in ts]
    out += [{"id": t, "status": "family", "name": name(t), "quote": q.get(f"{t}|family", "")} for t in dict.fromkeys(fam)]
    return out


def step_head(n, title, sub=""):
    st.markdown(f"<div class='stephd'><i>{n}</i><b>{html.escape(title)}</b></div>", unsafe_allow_html=True)
    if sub:
        st.caption(sub)


def page_clinical():
    stepper("clinical")
    f = ss.form
    who = " ".join(x for x in (f"{f['age']}-year-old" if f["age"] is not None else "", f["sex"] if f["sex"] != "unknown" else "") if x)
    st.title("Describe the patient")
    st.caption(f"Patient {f['name'] or f['case_id'] or 'unnamed'}" + (f" · {who}" if who else "")
               + (f" · {f['setting']}" if f["setting"] else ""))
    info = ss.get("ehr_info") or {}
    if info.get("case_id") == f["case_id"]:
        words = {"notes": ("clinical note", "clinical notes"), "problems": ("problem-list entry", "problem-list entries"),
                 "family history": ("family history entry", "family history entries"),
                 "observations": ("observation", "observations"), "images": ("image", "images")}
        got = ", ".join(f"{n} {words[k][n != 1]}" for k, n in info["read"].items() if n)
        where = "the demo EHR" if info["server"] == onco_ehr.BUNDLED else info["server"]
        st.caption(f"Opened from {where} over FHIR R4: {got or 'no records'}. Check and correct the findings below.")
    names = hpo_terms(HPO_RELEASE)

    # 1. the note: read as soon as it is entered, so its findings show up in step 2
    step_head(1, "Clinical note", "Paste or type the note: history, pathology, family history. Negations such as "
                                  "'no café-au-lait macules' are understood.")
    note = st.text_area("Clinical note", value=f["note"], height=170, label_visibility="collapsed",
                        placeholder="e.g. 34-year-old woman with medullary thyroid carcinoma and a pheochromocytoma. "
                                    "Her father had a thyroid tumour at 40.")
    reader_on = note_reader()
    if reader_on:
        # always enabled: a pasted note reaches the app only when the box loses focus, which this click does, so a
        # disabled button looked broken until the user clicked elsewhere first
        if st.button("Read findings from the note", key="read-note") and not note.strip():
            st.caption("Paste or type a note first.")
    else:
        st.caption("On this server the note is read for tumour results only; pick the findings in step 2.")
    if note != f["note"]:
        f.update(note=note, dropped=[])

    # 2. findings: those read from the note come pre-selected; untick one to leave it out, or add one it missed
    step_head(2, "Findings", "Read from the note and the patient's record, and selected for you. Untick any that "
                             "are wrong and add any that are missing.")
    auto = read_note(note, version=reader_version()) if note.strip() and reader_on else []
    # findings already in the record (an example's coded findings, an EHR problem list, or ones added by hand) are
    # shown and selected the same way as those read from the note
    ont = engine().ont
    rec = "From the patient's record (a coded finding)"
    auto += [{"id": names[n], "status": "present", "name": n, "quote": rec} for n in f["present"] if n in names]
    auto += [{"id": names[n], "status": "absent", "name": n, "quote": rec} for n in f["absent"] if n in names]
    auto += [{"id": t["id"], "status": "family", "name": ont.name(t["id"]), "quote": rec} for t in f["other_terms"]
             if t.get("status") == "family" and t["id"] in ont.terms]
    label = {"present": "{}", "absent": "No {}", "family": "In a relative: {}"}
    opts = {}
    for x in auto:
        opts.setdefault(label[x["status"]].format(x["name"][0].lower() + x["name"][1:] if x["status"] != "present"
                                                  else x["name"]), x)
    dropped = list(f["dropped"])
    if opts:
        keep = st.pills("Findings", list(opts), selection_mode="multi", label_visibility="collapsed",
                        default=[k for k, x in opts.items() if x["id"] not in f["dropped"]],
                        key="auto-" + hashlib.sha1(json.dumps([note, f["present"], f["absent"],
                                                               f["other_terms"]]).encode()).hexdigest()[:10])
        dropped = sorted({x["id"] for k, x in opts.items() if k not in keep})
        with st.expander(f"Where each finding came from · {len(opts)}"):
            for k, x in opts.items():
                st.markdown(f"<span class='small'><b>{html.escape(k)}</b> · {html.escape(x['quote'])}</span>",
                            unsafe_allow_html=True)
    elif note.strip() and reader_on:
        st.caption("No findings were recognised in the note yet. Add them below, or describe them in the note.")
    elif not f["present"] and not f["absent"]:
        st.caption("Findings read from the note will appear here.")

    f["dropped"] = dropped                  # kept while findings are added below (the chips are then redrawn)
    present, absent = f["present"], f["absent"]
    q = st.text_input("Add a finding", key="find-q", placeholder="Type a word and press Enter: thyroid, polyps, "
                      "café-au-lait…", help="Every word you type must start a word of the finding or of one of its "
                                           "synonyms, in any order: 'thyr carc' finds Medullary thyroid carcinoma.")
    if q.strip():
        hits = search_findings(q, HPO_RELEASE)
        rest = [h for h in hits if h["name"] not in present + absent]
        shown = rest[:FIND_MAX]
        if not hits:
            st.caption("No finding matches every word. Try fewer or shorter words.")
        elif not rest:
            st.caption("Every matching finding is already chosen.")
        else:
            st.caption(f"{len(rest)} finding{'s' if len(rest) != 1 else ''} match"
                       + (f"; the first {FIND_MAX} are listed. Add a word to narrow them." if len(rest) > FIND_MAX
                          else "."))
            # all matches in one box of fixed height that scrolls, like an open dropdown
            with st.container(height=min(46 * len(shown) + 18, 320), border=True, key="findbox"):
                for h in shown:
                    c1, c2, c3 = st.columns([5, 1, 1], vertical_alignment="center", gap="small")
                    c1.markdown(f"{html.escape(h['name'])}" + (f" <span class='small'>· {html.escape(h['via'])}</span>"
                                                               if h["via"] else ""), unsafe_allow_html=True)
                    c2.button("Present", key=f"add-present-{h['id']}", width="stretch", on_click=add_finding,
                              args=(h["name"], "present"))
                    c3.button("Absent", key=f"add-absent-{h['id']}", width="stretch", on_click=add_finding,
                              args=(h["name"], "absent"))
    if f["other_terms"]:
        st.caption(f"Also kept from the example: {len(f['other_terms'])} finding(s) marked as family history "
                   "or uncertain.")

    # 3. images
    n_img = sum(len(v) for v in f["images"].values())
    step_head(3, "Imaging", "Optional. Upload what you have and skip the rest. Each kind of image is "
                            "described by its own specialist prompt, which also checks the features of the syndromes the "
                            "note points to. Image findings count less than the note and never meet a referral criterion "
                            "on their own. On published cases, image findings did not clearly improve the ranking, so treat them "
                            "as a prompt to look, not as evidence.")
    uploads, removed = {}, set()
    with st.expander("Images" + (f" · {n_img} saved" if n_img else " · optional"),
                     expanded=bool(n_img) or not f["example"]):
        tabs = st.tabs([spec_["title"] + (f" ({len(f['images'].get(k, []))})" if f["images"].get(k) else "")
                        for k, spec_ in onco_images.SECTIONS.items()])
        for tab, (k, spec_) in zip(tabs, onco_images.SECTIONS.items()):
            with tab:
                st.caption(spec_["help"])
                saved = f["images"].get(k, [])
                if saved:
                    st.markdown("<span class='small'>Saved: " + html.escape(", ".join(
                        x["name"] + (" (prior" + (f", {x['date']}" if x.get("date") else "") + ")"
                                     if x.get("when") == "prior" else "") for x in saved)) + "</span>",
                        unsafe_allow_html=True)
                    thumbnails(saved, width=110)
                    if st.checkbox("Remove the saved images of this section", key=f"img-rm-{k}"):
                        removed.add(k)
                c1, c2 = st.columns([2, 1])
                mod = c2.selectbox("Kind", spec_["modalities"], key=f"img-mod-{k}")
                loc = c2.text_input("Tissue or body part", key=f"img-loc-{k}", placeholder="e.g. adrenal, colon",
                                    help="Optional. Pathology and scans are then checked only for the tumours "
                                         "this tissue or region can show.") if k in ("scan", "pathology") else ""
                cur = c1.file_uploader("Images" if not spec_["prior"] else "Current study", accept_multiple_files=True,
                                       type=["png", "jpg", "jpeg", "webp"], key=f"img-up-{k}")
                prior, pdate, cdate = [], None, None
                if spec_["prior"]:
                    c3, c4 = st.columns([2, 1])
                    prior = c3.file_uploader("Prior study of the same region (optional, to compare)",
                                             accept_multiple_files=True, type=["png", "jpg", "jpeg", "webp"],
                                             key=f"img-prior-{k}")
                    pdate = c4.date_input("Date of the prior study", value=None, key=f"img-pdate-{k}")
                    cdate = c4.date_input("Date of the current study", value=None, key=f"img-cdate-{k}")
                uploads[k] = ([(x, "current", cdate, mod, loc) for x in cur or []]
                              + [(x, "prior", pdate, mod, loc) for x in prior or []])

    # 4. what else is known
    step_head(4, "Family history and gene results", "Optional. Relatives named in the note are read automatically.")
    with st.expander("Family history of cancer" + (" · entered" if f["family"] else " · optional"),
                     expanded=bool(f["family"])):
        family = []
        for i, r in enumerate((f["family"] + [{}] * 4)[:max(4, len(f["family"]) + 1)]):
            c1, c2, c3 = st.columns([1.2, 2, 0.8])
            rel = c1.selectbox("Relative", RELATIVES, key=f"fam-rel-{i}", index=RELATIVES.index(r["relative"])
                               if r.get("relative") in RELATIVES else None, placeholder="Relative",
                               label_visibility="visible" if i == 0 else "collapsed")
            cancer = c2.text_input("Cancer", value=r.get("cancer") or "", key=f"fam-cancer-{i}",
                                   placeholder="e.g. breast cancer", label_visibility="visible" if i == 0 else "collapsed")
            age = c3.number_input("Age at diagnosis", min_value=0, max_value=120, key=f"fam-age-{i}",
                                  value=int(r["age"]) if r.get("age") is not None else None, placeholder="Age",
                                  label_visibility="visible" if i == 0 else "collapsed")
            family.append({"relative": rel, "cancer": cancer.strip(), "age": age})
        st.caption("Leave rows empty if not needed.")
    with st.expander("Known gene result" + (" · entered" if f["genes"] else " · optional"), expanded=bool(f["genes"])):
        genes = st.text_input("Genes with a pathogenic variant", value=f["genes"], placeholder="e.g. TP53")

    b2, b1, _gap = st.columns([1.8, 0.6, 4.5])
    submit = b2.button("Find likely diagnoses", type="primary", width="stretch", key="find")
    back = b1.button("Back", width="stretch", key="findings-back")
    rows = [{k: x for k, x in r.items() if x not in (None, "")} for r in family if r.get("cancer")]
    if back:
        # back to the patient step starts over: the fields of this record are cleared
        nav("patient", **fresh())
        st.rerun()
    if submit:
        if not (note.strip() or present or absent or any(uploads.values()) or f["images"]):
            st.error("Please enter a note, some findings or an image.")
            return
        both = sorted(set(present) & set(absent))
        if both:
            st.error("Marked both present and absent: " + ", ".join(both) + ". Keep each finding in one list.")
            return
        images = {k: [x for x in v if k not in removed] for k, v in f["images"].items()}
        for k, ups in uploads.items():
            for up, when, date, mod, loc in ups:
                x = dict(save_upload(up, k, when, date), modality=mod, location=" ".join(str(loc or "").split())[:80])
                if x["path"] not in {y["path"] for y in images.get(k, [])}:
                    images.setdefault(k, []).append(x)
        f.update(note=note, present=present, absent=absent, genes=genes, family=rows, dropped=dropped,
                 images={k: v for k, v in images.items() if v}, case_id=f["case_id"] or time.strftime("patient-%H%M%S"))
        ss.gene_demo = None
        spec = spec_from_form()
        old = ss.get("spec") or {}
        if old.get("case_id") == spec["case_id"]:      # results entered for this patient stay
            spec.update({k: old.get(k) or [] for k in ("gene_results", "tumour_results", "tests")})
        if run(spec, "Reading the findings and ranking the rare diseases…", at_least=1.5 if not f["images"] else 0):
            if f["images"]:
                with st.spinner("Describing the images (one specialist prompt per kind of image)…"):
                    spec["images"], spec["images_note"] = describe_images(f, ss.assessment)
                if spec["images"]:
                    run(spec, "Ranking again with the image findings…")
                elif spec["images_note"]:
                    # nothing was read from the images, so the ranking is unchanged: keep it and add the note, instead
                    # of analysing the whole record again (about 20 s for the Carney example on a cold cache)
                    ss.assessment = {**ss.assessment, "images_note": spec["images_note"]}
                    ss.spec = spec
            if not ss.assessment["present"]:
                gone = [x["term"] for x in ss.assessment.get("absent") or []]
                st.error(("Only findings the patient does not have were read (" + ", ".join(gone[:4])
                          + (" and more" if len(gone) > 4 else "") + "). Add at least one finding the patient has, "
                          "in the note or from the list.") if gone else
                         "No findings were recognised. Pick them from the list.")
                return
            go("results")


def around(sentence, words, width=70):
    """The part of a note sentence around the words a finding was read from, those words in bold (HTML). A sentence can
    hold several findings ('autism and seizures'), so the words show which part is this finding's."""
    i = sentence.lower().find(words.lower()) if words else -1
    if i < 0:
        return html.escape(sentence[:width * 2] + ("…" if len(sentence) > width * 2 else ""))
    a, b = max(0, i - width), min(len(sentence), i + len(words) + width)
    return (("…" if a else "") + html.escape(sentence[a:i]) + "<b>" + html.escape(sentence[i:i + len(words)]) + "</b>"
            + html.escape(sentence[i + len(words):b]) + ("…" if b < len(sentence) else ""))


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
        return f"Open {ref} on PubMed ↗", literature_link(ref, finding)
    if ref.startswith("OMIM"):
        return f"Open {ref} ↗", f"https://omim.org/entry/{ref.split(':')[-1]}"
    if ref.startswith("ORPHA"):
        return f"Open {ref} ↗", f"https://www.orpha.net/en/disease/detail/{ref.split(':')[-1]}"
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


def note_words(ev_text, quotes, words):
    """(sentence, words) the patient item's finding was read from in the note, or (None, None)."""
    hit = re.search(r"'([^']+)'", ev_text)
    key = next((kk for kk in quotes if hit and kk.endswith(("|present", "|absent"))
                and engine().ont.name(kk.split("|")[0]) == hit.group(1)), None)
    return (quotes[key], (words or {}).get(key)) if key else (None, None)


def patient_line(ev, key, quotes, words, added=False):
    hit = re.search(r"'([^']+)'", ev["text"])
    label = tag("Patient record", "record") + (tag("matched by the system", "hpo",
                                                   title="The statement cites only knowledge-base evidence; this is the "
                                                         "patient's own finding it is about.") if added else "")
    st.markdown(label + f"<span class='small'>{html.escape(plain(ev['text']))}</span>", unsafe_allow_html=True)
    q, w = note_words(ev["text"], quotes, words)
    if q:
        st.markdown(f"<div class='small'>In the note: “{around(q, w, 45)}”</div>", unsafe_allow_html=True)
        st.button("Show in the note", key=key, width="stretch", on_click=nav, args=("evidence",),
                  kwargs={"evidence": {"quote": q, "words": w, "title": hit.group(1) if hit else ""}})
    else:
        st.caption("Entered directly as a finding.")


def evidence_links(x, key, quotes, words=None):
    finding = fit(x)["finding"]
    for k, ev in enumerate(x.get("evidence", [])):
        if ev["id"].startswith("P"):
            patient_line(ev, f"{key}-q{k}", quotes, words)
        else:
            st.markdown(tag("HPO annotation", "hpo") + f"<span class='small'>{html.escape(plain(ev['text']))}</span>"
                        + "<div class='small'>Disease features curated from the papers listed.</div>",
                        unsafe_allow_html=True)
            gone = re.search(r"shows '([^']+)'.*the patient record does not mention this finding", ev["text"])
            if gone:
                # the patient side of a 'not recorded' statement: nothing about it in the note or the findings entered
                st.markdown(tag("Patient record", "record") + f"<span class='small'>Nothing recorded about "
                            f"{html.escape(gone.group(1).lower())}: not in the note or the findings entered.</span>",
                            unsafe_allow_html=True)
            for ref in ev.get("refs", [])[:4]:
                link = ref_link(ref, finding)
                if link:
                    st.link_button(link[0], link[1], width="stretch")
    for k, ev in enumerate(x.get("paired") or []):
        patient_line(ev, f"{key}-pq{k}", quotes, words, added=True)


# One set of words for the referral level, everywhere: Refer, Consider review, Low.
TIERS = {"criteria": ("Refer", "refer", "A testing guideline or criterion is met; each one names its source."),
         "pattern": ("Consider review", "consider",
                     "No guideline criterion is met, but the findings point to a cancer predisposition syndrome."),
         "low": ("Low", "low", "No criterion is met and the findings do not point to a syndrome. This does not rule one out.")}
ONC_LEVEL = {"suggested": ("Refer", "refer"), "raised": ("Refer", "refer"), "low": ("Low", "low")}


def level_note(level):
    flag = evaluation().get("held referral", {})
    sens = number(flag.get("referral, tiers 1 and 2: sensitivity, CPS patients"))
    spec = number(flag.get("referral, tiers 1 and 2: specificity, other tumour patients"))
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
    """The answer at a glance, under the answer sentence: referral level, testing yield, genes to test."""
    fl = a["flag"]
    label, tone, _note = tier_of(fl)
    fg = TONE[tone][0]
    y = fl.get("yield")
    yld = (f"<div class='big band'>{yield_band(y['yield'] / y['prior'])}</div><div class='why'>chance a gene panel "
           "finds a variant, compared with any patient with cancer; a relative score, not calibrated (numbers under "
           "Why refer?)</div>") if y else \
        "<div class='big'>–</div><div class='why'>Not estimated without a tumour.</div>"
    key = lead_genes(a) + [g for g in a["genes"] if g not in a["panel"]]
    rest = [g for g in a["panel"] if g not in key]
    genes = ("<div class='chips'>" + "".join(f"<span class='chip key'>{html.escape(g)}</span>" for g in key[:6])
             + "".join(f"<span class='chip'>{html.escape(g)}</span>" for g in rest[:max(0, 6 - len(key))])
             + (f"<span class='chip more'>+{len(key) + len(rest) - 6} more</span>" if len(key) + len(rest) > 6 else "")
             + "</div>") if a["panel"] else \
        "<div class='why'>None</div>"
    st.markdown("<div class='verdict'>"
                f"<div><div class='eyebrow'>Germline referral</div>{tag(label, tone, 'tier')}"
                f"<div class='meter'><div style='width:{max(1, fl['share'] * 100):.0f}%;background:{fg}'></div></div>"
                f"<div class='small' title='With no guideline criterion met, a review is suggested when most of the "
                f"likelihood is on inherited cancer syndromes'>Likelihood on inherited cancer syndromes: "
                f"{share_band(fl['share']).lower()}</div></div>"
                f"<div><div class='eyebrow'>Testing yield</div>{yld}</div>"
                f"<div><div class='eyebrow'>Genes to test first</div>{genes}</div>"
                "</div>", unsafe_allow_html=True)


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

    lead = set(g for s in (a.get("syndromes") or [])[:1] for g in s["genes"]) | set(a["genes"])
    if a["panel"]:
        block(f"Germline gene panel ({len(a['panel'])} genes)", "<div class='chips'>" + "".join(
            f"<span class='chip{' key' if g in lead else ''}'>{html.escape(g)}</span>"
            for g in sorted(a["panel"], key=lambda g: (g not in lead, g))) + "</div><div class='small'>From the leading "
            "syndrome families and the criteria met; the leading family's genes are highlighted.</div>")
    if a.get("after_gene"):
        block(f"Ranking with the reported gene ({html.escape(', '.join(a['genes']))})",
              "<ol style='margin:4px 0 0 0;padding-left:20px'>" + "".join(f"<li>{html.escape(x['name'])}</li>"
                                                                       for x in a["after_gene"]) + "</ol>")

    rules = fl.get("rules") or []
    if rules:
        block("Family history criteria", "<ul>" + "".join(
            (f"<li>{html.escape(x['reason'])} " if x["reason"].lower().startswith(x["rule"].lower()) else
             f"<li><b>{html.escape(x['rule'])}</b>: {html.escape(x['reason'])} ") +
            f"<span class='muted'>({html.escape(', '.join(x['genes']))})</span></li>" for x in rules)
            + "</ul><div class='small'>Approximations without a pedigree (generations and sides of the family are not "
              "checked). Meeting one raises the level to Refer.</div>", met=True)
    whole = fl.get("patient_rules") or []
    if whole:
        block("Whole-patient criteria", "<ul>" + "".join(
            (f"<li>{html.escape(x['reason'])} " if x["reason"].lower().startswith(x["rule"].lower()) else
             f"<li><b>{html.escape(x['rule'])}</b>: {html.escape(x['reason'])} ")
            + (f"<span class='muted'>({html.escape(', '.join(x['genes']))})</span>" if x["genes"] else "")
            + f"<br><span class='small'><i>{html.escape(x['source'])}</i></span></li>" for x in whole)
            + "</ul><div class='small'>Each criterion raises the level to Refer.</div>", met=True)
    alone = fl.get("tumour_rules") or []
    if alone:
        block("The patient's tumours meet a testing guideline", "<ul>" + "".join(
            (f"<li>{html.escape(x['reason'])} " if x["reason"].lower().startswith(x["rule"].lower()) else
             f"<li><b>{html.escape(x['rule'])}</b>: {html.escape(x['reason'])} ") +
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
        block(f"Expected germline testing yield: {y['yield'] / y['prior']:.1f}× that of unselected patients with cancer",
              f"<div class='small'>Relative to the {y['prior']:.0%} of unselected patients with cancer in whom a germline "
              f"panel finds a pathogenic variant (model rate {y['yield']:.0%}); driven by {html.escape(y['driver'])}"
              + (" (largest contributions: " + ", ".join(f"{g} {v:.1%}" for g, v in top if v >= 0.005) + ")"
                 if any(v >= 0.005 for _, v in top) else "")
              + ". Built from published cohorts. Against published yields by cancer type it is right to about 1.15-fold "
                "on the relative scale, but overstates ovarian cancer and cannot go below the starting rate for cancers "
                "without carrier tables (results/yield_calibration.md), so read it as a relative score.</div>")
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
    st.button("See the evidence and the weak spots", key="to-validation", on_click=nav, args=("validation",),
              kwargs={"back_to": "results"})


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
            b = c = st
            b.markdown("<div class='small'>Findings only</div><ol style='margin:4px 0 0 0;padding-left:20px'>" + "".join(
                f"<li>{html.escape(x['name'])}</li>" for x in shown["before"]) + "</ol>", unsafe_allow_html=True)
            c.markdown(f"<div class='small'>With {html.escape(shown['gene'])}: pathogenic</div>"
                       "<ol style='margin:4px 0 0 0;padding-left:20px'>" + "".join(
                           f"<li>{html.escape(x['name'])}"
                           + (f" <span class='muted'>· was #{shown['ranks'][x['id']]}</span>"
                              if shown["ranks"].get(x["id"]) not in (None, i)
                              else " <span class='muted'>· new</span>" if x["id"] not in shown["ranks"] else "")
                           + "</li>" for i, x in enumerate(a["after_gene"], 1)) + "</ol>", unsafe_allow_html=True)
            st.caption("A variant supports a diagnosis but does not confirm it. Clear it under 'Results entered'.")
        return
    if not gene or a["genes"]:
        return
    with card("genedemo"):
        st.markdown(f"<div class='sub' style='margin-top:0'>What if we add the gene?</div><div class='small' "
                    f"style='margin-bottom:8px'>The paper reports a {html.escape(gene)} variant.</div>",
                    unsafe_allow_html=True)
        if st.button(f"Add {gene}: pathogenic", type="primary", width="stretch"):
            before = a["combined"][:5]
            ss.gene_demo = {"gene": gene, "before": [{"id": x["id"], "name": x["name"]} for x in before],
                            "ranks": {x["id"]: i for i, x in enumerate(a["combined"], 1)}}
            for s in a["syndromes"] + a["syndromes_only"]:
                for m in s["members"]:
                    ss.gene_demo["ranks"].setdefault(m["id"], m["rank"])
            if run(dict(ss.spec, gene_results=(ss.spec.get("gene_results") or []) + [gene_row(gene)])):
                st.rerun()


def page_results():
    stepper("results")
    a, spec = ss.get("assessment"), ss.get("spec")
    if not a:
        st.info("No results yet.")
        st.button("Start", on_click=nav, args=("patient",))
        return
    key = a["case"]
    actions = ss.actions.setdefault(key, {"picked": None, "rejected": []})
    quotes, words = a["read"]["quotes"], a["read"].get("words") or {}
    # For display only: a published example without sex or age in its file shows what its source paper reports
    _t, card_sex, card_age = EXAMPLE_CARDS.get(ss.form.get("example") or "", ("", None, None))
    sex, age = a["meta"].get("sex") or card_sex, a["meta"].get("age") or card_age
    who = ", ".join(x for x in (f"{age}-year-old" if age else "",
                                {"female": "woman", "male": "man"}.get((sex or "").lower(), sex or "")) if x)
    who = who.replace("-year-old, ", "-year-old ")
    present, absent = a["present"], a["absent"]
    by_id = {t["id"]: t for t in present}

    src = (load_json(ROOT / ss.form["example"], {}).get("source") or {}) if ss.form.get("example") else {}
    cite = (f" · published case <a href='https://pubmed.ncbi.nlm.nih.gov/{html.escape(src['pmid'])}/' target='_blank'>"
            f"PMID {html.escape(src['pmid'])}</a>" + (f" ({html.escape(src['licence'])})" if src.get("licence") else "")
            ) if src.get("pmid") else ""
    h1, h3, h4 = st.columns([5, 1.1, 1.4], vertical_alignment="center")
    avatar = asset_svg({"female": "patient-female.svg", "male": "patient-male.svg"}.get((sex or "").lower(), "patient.svg"), 46)
    h1.markdown(f"<div class='pt'><span class='avatar'>{avatar}</span><div><h2>{html.escape(who.capitalize() or 'Patient')}</h2>"
                f"<div class='muted' style='margin-top:2px'>{len(present)} finding"
                f"{'' if len(present) == 1 else 's'}" + (f", {len(absent)} absent" if absent else "") + f"{cite}</div></div></div>",
                unsafe_allow_html=True)
    h3.button("Edit findings", width="stretch", on_click=nav, args=("clinical",))
    h4.button("Start a new patient", type="primary", width="stretch", on_click=nav, args=("patient",), kwargs=fresh())
    shown_chips = present[:10]
    chips = "".join(f"<span class='chip{' img' if t.get('reliability', 1) < 1 else ''}'"
                    + (" title='From an image, counted at " + f"{t['reliability']:.0%}'" if t.get("reliability", 1) < 1 else "")
                    + f">{html.escape(t['term'])}</span>" for t in shown_chips) + \
        "".join(f"<span class='chip no'>no {html.escape(t['term'].lower())}</span>" for t in absent[:4])
    more = len(present) - len(shown_chips) + max(0, len(absent) - 4)
    if more:
        chips += f"<span class='chip more'>{more} more</span>"
    st.markdown(f"<div class='chips' style='margin-bottom:6px'>{chips}</div>", unsafe_allow_html=True)
    if ss.get("stale"):
        st.warning("The last update failed, so these results are from before it. Fix the problem and run it again.")
    if a.get("images_note"):
        st.warning(a["images_note"])
    if spec and spec["note"].strip() and not a["read"]["note_read"]:
        st.caption("The note was read for tumour results only; findings come from the lists on the findings page.")
    if len(present) < 3:
        st.warning(f"Insufficient evidence: only {len(present)} finding{'' if len(present) == 1 else 's'} present. "
                   "The list below is a weak starting point, not a differential; add more findings.")
    answer_line(a)
    prior_changes(a)
    decision_row(a)

    def short(name, n=48):
        return name if len(name) <= n else name[:n - 1].rstrip(" ,") + "…"

    fstatus = {x["id"]: x for x in a.get("followup_status") or []}

    def status(d):
        x = fstatus.get(d["id"])
        def why():
            text = x.get("why") or ""
            if len(text) <= 120:
                return f"<div class='small' style='margin:2px 0 4px 0'>{html.escape(text)}</div>" if text else ""
            return f"<details class='more'><summary>Why</summary>{html.escape(text)}</details>"
        if x and x["status"] == "confirmed":
            label = ("Fits the variant, as does " + ", ".join(x["tied"]) if x.get("tied")
                     else "Molecular evidence reported: needs clinical review")
            return tag(label, "supports", title=x["why"]) + why()
        if x and x["status"] == "also fits the variant":
            return tag("Also fits the variant", "supports", title=x["why"]) + why()
        if x and x["status"] == "same gene, fits less":
            return tag("Same gene, fits less well", "missing", title=x["why"]) + why()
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
        st.markdown(ground, unsafe_allow_html=True)
        st.markdown("<div class='sub'>Why it fits</div>", unsafe_allow_html=True)
        fits = [fit(x) for x in g.get("supports", [])]
        for k, x in enumerate(fits[:3]):
            freq = ("" if x["freq"] is None else
                    f"{x['freq']}% of patients with it have {x['via'].lower()} (a broader term)" if x["via"] else
                    f"Seen in {x['freq']}% of patients with it")
            c1, c2 = st.columns([4, 1.4], vertical_alignment="center")
            c1.markdown(f"<div class='fitrow'><b>{html.escape(x['finding'])}</b>{strength_tag(x['strength'])}"
                        + (f"<span class='fq'>{html.escape(freq)}</span>" if freq else "") + "</div>", unsafe_allow_html=True)
            with c2.popover("Evidence", width="stretch"):
                st.caption(f"{x['strength'].capitalize()} evidence for {d['name']}")
                evidence_links(x["item"], f"{d['id']}-fit{k}", quotes, words)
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
                       "are hidden. Each statement is shown beside the evidence it cites. When a statement cites only "
                       "the knowledge base, the patient's own matching finding is shown with it.")
            for sec, (title, tone) in SECTIONS.items():
                sents = g.get(sec, [])
                if not sents:
                    continue
                st.markdown(f"<div class='sub'>{tag(title, tone)}</div>", unsafe_allow_html=True)
                if sec == "expected_but_missing":
                    st.caption("The patient's side of each is that nothing is recorded about it, so each cites the "
                               "knowledge base. Worth asking about or examining for.")
                for j, x in enumerate(sents):
                    srcs = (["patient record"] if any(ev["id"].startswith("P") for ev in x.get("evidence", [])) else []) \
                        + list(x.get("sources") or [])
                    c1, c2 = st.columns([1, 1.15], gap="medium")
                    c1.markdown(f"{html.escape(plain(x['text']))}<br>{source_chips(srcs)}", unsafe_allow_html=True)
                    with c2:
                        evidence_links(x, f"{d['id']}-{sec}{j}", quotes, words)
                    if j < len(sents) - 1:
                        st.markdown("<hr style='margin:6px 0;opacity:.25'>", unsafe_allow_html=True)
            if d["removed"]:
                st.markdown(f"<div class='sub'>{tag(f'Hidden by the checks ({k_rm})', 'missing')}</div>",
                            unsafe_allow_html=True)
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
            for sec, (title, tone) in SECTIONS.items():
                if not res["kept"].get(sec):
                    continue
                st.markdown(f"<div class='sub'>{tag(title, tone)}</div>", unsafe_allow_html=True)
                for y in res["kept"][sec]:
                    fix = (f"<br><span class='muted'>Repaired: {html.escape('; '.join(y['repaired']))}</span>"
                           if y.get("repaired") else "")
                    fix += "".join(f"<br><span class='muted'>Patient record (matched by the system): "
                                   f"{html.escape(plain(ev['text']))}</span>" for ev in y.get("paired") or [])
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
            text = st.text_area("Sentence to check", value=plan.get(kind, base), height=130,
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
        with st.expander(f"Compare with #2, {short(second['name'], 40)}"):
            c1, c2 = st.columns(2)
            for col, d in ((c1, top), (c2, second)):
                fits = [fit(x) for x in (d.get("grounded") or {}).get("supports", [])]
                rows = [f"{html.escape(x['finding'])} {strength_tag(x['strength'])}"
                        + (f" <span class='muted'>({x['freq']}%)</span>" if x["freq"] is not None else "") for x in fits[:4]]
                miss = ", ".join(html.escape(fit(x)["finding"].lower())
                                 for x in (d.get("grounded") or {}).get("expected_but_missing", [])[:2])
                col.markdown(f"<b>{html.escape(d['name'])}</b>"
                             "<div class='cmp'>" + ("<br>".join(rows) or "<span class='muted'>no finding points to it alone</span>")
                             + "</div>" + (f"<span class='small'>Usually seen but not recorded: {miss}</span>" if miss else ""),
                             unsafe_allow_html=True)

    def disease_list():
        lst = a["combined"]
        top = lst[0]
        nxt = lst[1]["probability"] if len(lst) > 1 else None
        with card("hero"):
            st.markdown(f"<div class='hero {'rejected' if top['id'] in actions['rejected'] else ''}'><div class='row'>"
                        f"<div><div class='eyebrow' style='margin:0'>"
                        f"{'Fits the reported gene' if top.get('lifted') else 'Most likely'}</div>"
                        f"<div class='hname'>{html.escape(top['name'])}</div>{status(top)}</div>"
                        f"<div class='num'><b>{pct(top['probability'])}</b>"
                        f"<span>{lead_band(top['probability'], nxt).lower()}</span></div></div>"
                        f"<div class='bar'><div style='width:{max(2, top['probability'] * 100):.0f}%'></div></div></div>",
                        unsafe_allow_html=True)
            if top.get("lifted"):
                st.caption("Moved to the top because a disease-causing variant in its gene was reported. On the "
                           "findings alone it was "
                           + ("outside the top 8." if top.get("gene_added") else f"#{top['lifted']}."))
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

    def other_list():
        lst = a["combined"]
        if len(lst) > 1:
            # The first three are always shown; the rest stay folded so the page does not run long.
            for n, d in enumerate(lst[1:], 2):
                if n == 5 and not st.toggle(f"Show {len(lst) - 4} more", key=f"more-{key}"):
                    break
                tag_ = ("  · your pick" if actions["picked"] == d["id"] else "  · ruled out" if d["id"] in actions["rejected"]
                        else "  · reported in the paper" if d["id"] in {t["id"] for t in a["truth"]} else "")
                syn = "  · cancer syndrome" if d["cps"] else ""
                with st.expander(f"{n}.  {short(d['name'], 60)}{syn}{tag_}"):
                    st.markdown(status(d) + f"<div class='bar'><div style='width:{max(2, d['probability'] * 100):.0f}%'>"
                                "</div></div>", unsafe_allow_html=True)
                    details(d)

    def findings_tab():
        dropped = a["read"]["dropped"]
        st.caption("If something was read wrongly, remove it and the results update."
                   + (f" {len(dropped)} removed by you." if dropped else ""))
        if a["read"].get("conflicts"):
            st.warning("The record says both that the patient has and does not have: "
                       + ", ".join(a["read"]["conflicts"]) + ". Counted as present; remove it below if that is wrong.")
        for i, t in enumerate(present + absent):
            c1, c2 = st.columns([7, 1], vertical_alignment="center")
            status_ = "present" if t["id"] in by_id else "absent"
            wkey = t["id"] + "|" + status_
            q = quotes.get(wkey)
            said = f"<span class='small'>“{around(q, words.get(wkey), 40)}”</span>" if q else ""
            c1.markdown((tag("Present", "supports") if status_ == "present" else tag("Absent", "against"))
                        + (tag("Tumour", "refer") if t.get("tumour") else "")
                        + (tag(f"Image, counted at {t['reliability']:.0%}", "hpo") if t.get("reliability", 1) < 1 else "")
                        + f"<b>{html.escape(t['term'])}</b> {said}", unsafe_allow_html=True)
            if c2.button("Remove", key=f"drop-{i}-{t['id']}", width="stretch"):
                if run(dict(spec, dropped=sorted(set(dropped) | {t["id"]}))):
                    st.rerun()
        if dropped and st.button("Restore all findings"):
            if run(dict(spec, dropped=[])):
                st.rerun()

    def images_tab():
        for sec in a["images"]:
            st.markdown(f"<div class='sub'>{html.escape(sec['title'])} <span class='muted'>· {sec['n_images']} image"
                        f"{'' if sec['n_images'] == 1 else 's'}" + (f", {sec['n_prior']} prior" if sec["n_prior"] else "")
                        + (f" · described by {html.escape(sec['model'])}" if sec["model"] else "") + "</span></div>",
                        unsafe_allow_html=True)
            thumbnails(sec.get("paths") or [])
            if sec["error"]:
                st.warning(f"Not described: {sec['error']}.")
                continue
            if sec["text"]:
                st.markdown("<div class='doc'>" + html.escape(sec["text"]) + "</div>", unsafe_allow_html=True)
            if sec["changes"]:
                st.markdown("<div class='small' style='margin-top:6px'><b>Compared with the prior study</b> "
                            "(growth called at RECIST 1.1's 20% and 5 mm):</div><ul class='small'>" + "".join(
                                f"<li><b>{html.escape(x['change'] or 'not compared')}</b>: {html.escape(x['lesion'])}"
                                + (f" ({html.escape(x['details'])})" if x["details"] else "") + "</li>"
                                for x in sec["changes"]) + "</ul>", unsafe_allow_html=True)
            if sec["checklist"]:
                shown_ = [x for x in sec["checklist"] if x["answer"] != "not answered"]
                st.markdown("<div class='small' style='margin-top:6px'><b>Checked for the leading syndromes</b>: "
                            + "; ".join(f"{html.escape(x['name'])}: {html.escape(x['answer'])}" for x in shown_)
                            + "</div>" if shown_ else "<div class='small'>The checklist was not answered.</div>",
                            unsafe_allow_html=True)
            n = len(sec["present"]) + len(sec["absent"])
            need, of = sec.get("agree") or (1, 1)
            notes = ([f"Described {of} times; kept the findings at least {need} of the {of} descriptions report."]
                     if of > 1 else [])
            if not sec.get("region"):
                notes.append("Absent findings from images are used only when a tissue or body part is entered.")
            if sec.get("dropped"):
                notes.append("Dropped as not shown by this kind of image" + (f" or outside {sec['region']}" if
                             sec.get("region") else "") + ": " + ", ".join(sec["dropped"]) + ".")
            if notes:
                st.caption(" ".join(notes))
            st.caption(f"{n} finding{'' if n == 1 else 's'} read from this section, each counted at "
                       f"{sec['reliability']:.0%} "
                       + ("(measured: share of a vision model's findings that matched the radiologist, parent repo)."
                          if sec["measured"] else "(not measured for this kind of image yet; the scan value is used).")
                       + " Image findings never meet a referral criterion on their own.")

    def how_tab():
        tiers = "".join(f"<div class='lv'>{tag(l, t)}<span>{d}</span></div>" for l, t, d in [
            ("Refer", "refer", "A testing guideline or criterion is met."),
            ("Consider review", "consider", "No criterion, but most of the probability is on cancer syndromes."),
            ("Low", "low", "Neither.")])
        strength = " ".join(strength_tag(k) for k in ("very strong", "strong", "moderate"))
        tiles = [("Germline referral", tiers),
                 ("The order", "Combines the evidence of each finding, how well all the findings match each disease's "
                  "known features, and published patients with the disease who had similar findings."),
                 ("The % and clear lead", f"The model's estimate among {a['n_diseases']:,} rare diseases, calibrated "
                  "on held-out published patients, not on clinic patients. Look-alike diseases share the chance. "
                  "Clear lead, ahead and close call say how far the first disease is ahead of the second: at least "
                  "10 times, at least twice, or less."),
                 ("Strength of a finding", f"<div style='margin:2px 0 6px 0'>{strength}</div>How strongly a finding "
                  "points to the disease: a likelihood ratio of at least 100, 10 or 3."),
                 ("Checked statements", "Every sentence of the explanation was checked against the evidence it cites. "
                  "Sentences that failed are hidden and listed with the reason."),
                 ("Images", "Each kind of image (scan, pathology, blood, skin, endoscopy, eye) is described by its "
                  "own specialist prompt, which also checks the features of the leading syndromes and compares a scan "
                  "with a prior one. Image findings count at 20% and never meet a referral criterion on their own. On published "
                  "case reports they did not clearly improve the ranking."),
                 ("Germline and tumour results", "Pathogenic or likely pathogenic variants rank their diseases first; "
                  "zygosity decides which disease of the gene fits. A VUS is never used. A negative panel lowers its "
                  "genes' diseases 10x. An abnormal tumour test can meet a referral criterion."),
                 ("Your judgement", "Pick as most likely and Rule out record your decision. Entering a test or gene "
                  "result updates the list.")]
        st.markdown("<div class='weak how2'>" + "".join(f"<div><b>{t}</b>{d}</div>" for t, d in tiles) + "</div>",
                    unsafe_allow_html=True)
        st.markdown("<div class='small' style='margin-top:12px'>How this was produced: "
                    + ("findings read from the note by the hoofbeats rules reader and entered by hand; "
                       if a["read"]["note_read"] else "findings entered by hand; ")
                    + (f"images described by {', '.join(sorted({x['model'] for x in a['images'] if x['model']}))} "
                       "(one prompt per kind of image); " if any(x.get("model") for x in a.get("images") or []) else "")
                    + "tumour results read from the note; diseases ordered by the combined ranker (findings, disease "
                      "profiles and similar published patients); explanations written from the evidence and checked "
                      f"sentence by sentence; HPO {HPO_RELEASE}, Phenopacket Store {STORE_RELEASE}"
                    + (", with this patient's own papers removed" if a["papers"] else "") + ".</div>",
                    unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([2.2, 1], gap="large")
    with left:
        disease_list()
        st.markdown("<div class='sect'>Other possibilities</div>", unsafe_allow_html=True)
        other_list()
        st.markdown("<div class='sect'>Details</div>", unsafe_allow_html=True)
        names_ = ["Why refer?", f"What was read ({len(present) + len(absent)})", "All cancer syndromes", "How it works"]
        if a.get("images"):
            names_.insert(2, f"Images ({sum(x['n_images'] for x in a['images'])})")
        tabs = dict(zip(names_, st.tabs(names_)))
        with tabs[names_[0]]:
            criteria_tab(a)
        with tabs[names_[1]]:
            findings_tab()
        if a.get("images"):
            with tabs[names_[2]]:
                images_tab()
        with tabs["All cancer syndromes"]:
            syndromes_tab(a)
        with tabs["How it works"]:
            how_tab()
    with right:
        st.markdown("<div class='eyebrow' style='margin-top:4px'>Actions</div>", unsafe_allow_html=True)
        top_box = st.container()
        nc2 = st.container()
        with top_box:
            gene_demo(a)
            test_slot = st.container()   # "Enter a test result" goes here, above the (long) list of suggested tests
            nt = a.get("next_tests") or {"separate": [], "diseases": {}}

            def test_line(x):
                return (f"<div class='ns'><b>{html.escape(x['test'][:1].upper() + x['test'][1:])}</b><span>Looks for "
                        + html.escape(", ".join(t["name"] for t in x["terms"][:2]).lower())
                        + f". If positive: {x['post_test_if_positive']:.0%}. "
                        f"If negative: {x['post_test_if_negative']:.1%}. Effort {x['burden']} of 5.</span></div>")
            picked = next((d for d in a["combined"] if d["id"] == actions["picked"]), None)
            confirmed = [x for x in a.get("followup_status") or [] if x["status"] == "confirmed"]
            steps = a.get("next_steps") or []
            with card("next"):
                st.markdown("<div class='sub' style='margin-top:0'>Next steps</div>", unsafe_allow_html=True)
                for x in confirmed:
                    who = onco_fu.or_list([f"**{n}**" for n in [x["name"]] + list(x.get("tied") or [])])
                    st.markdown(f"Molecular evidence reported for {who}. It needs clinical review (the report and the "
                                "findings) before the diagnosis is confirmed.")
                    st.caption(x["why"][:1].upper() + x["why"][1:] + ".")
                    if x.get("surveillance"):
                        st.markdown("<div class='small'><b>Surveillance in published guidance</b> (a summary; the "
                                    "care team decides):</div><ul class='small'>" + "".join(
                                        f"<li>{html.escape(v['test'])}: {html.escape(v['interval'])} from age "
                                        f"{v['start_age']}" + (" (due now)" if v.get("now") else "")
                                        + f"<br><i>{html.escape(v['source'])}</i></li>" for v in x["surveillance"])
                                    + "</ul>", unsafe_allow_html=True)
                for i, x in enumerate(steps, 1):
                    st.markdown(f"<div class='ns'><b><span class='stepn'>{i}</span>{html.escape(x['test'])}</b>"
                                f"<span class='who'>Who: {html.escape(x['who'])} · effort {x['effort']} of 5</span>"
                                f"<span>{html.escape(x['why'][:1].upper() + x['why'][1:])}."
                                + (f" Then: {html.escape(x['next'])}." if x.get("next") else "") + "</span></div>",
                                unsafe_allow_html=True)
                if picked and not a["genes"]:
                    genes = sorted(engine().r.db.disease_genes.get(picked["id"], ()))
                    st.markdown(f"<div class='sub'>To confirm or rule out {html.escape(short(picked['name'], 40))}</div>",
                                unsafe_allow_html=True)
                    st.markdown(f"**Germline testing of {', '.join(genes)}**" if genes else "No gene is known for this disease.")
                    for x in nt["diseases"].get(picked["id"], [])[:3]:
                        st.markdown(test_line(x), unsafe_allow_html=True)
                    miss = [fit(x)["finding"] for x in (picked.get("grounded") or {}).get("expected_but_missing", [])[:3]]
                    if miss:
                        st.markdown("<span class='small'>Also check for: " + html.escape(", ".join(miss).lower()) + "</span>",
                                    unsafe_allow_html=True)
                elif nt["separate"] and not confirmed:
                    st.markdown("<div class='sub'>Tests that tell the leading diseases apart</div>", unsafe_allow_html=True)
                    names = {d["id"]: d["name"] for d in a["combined"]}
                    for x in nt["separate"]:
                        parts = ", ".join(f"{short(names[d].split(',')[0], 28)} {pct(p)}" for d, p in x["p_pos"].items() if d in names)
                        st.markdown(f"<div class='ns'><b>{html.escape(x['test'][:1].upper() + x['test'][1:])}</b><span>Looks for "
                                    + html.escape(", ".join(t["name"] for t in x["terms"][:2]).lower())
                                    + f". Positive in: {html.escape(parts)}. Effort {x['burden']} of 5.</span></div>",
                                    unsafe_allow_html=True)
                    st.caption("Pick a disease to see the tests that confirm or rule it out.")
                elif not steps and not confirmed:
                    st.markdown("<div class='small'>Check for these findings; they best tell the top diseases apart.</div>",
                                unsafe_allow_html=True)
                    for x in a["next_findings"][:4]:
                        st.markdown(f"<div class='ns'><b>{html.escape(x['term'])}</b></div>", unsafe_allow_html=True)
            offered = {x["test"]: x for x in (nt["diseases"].get(picked["id"], []) if picked else []) + nt["separate"]
                       if x["terms"]}
            done = {x["test"] for x in spec.get("tests", [])}
            offered = {k: v for k, v in offered.items() if k not in done}
            with test_slot, card("test-entry"):
                st.markdown("<div class='sub' style='margin-top:0'>Enter a result</div>", unsafe_allow_html=True)
                t_gene, t_tumour, t_other = st.tabs(["Germline", "Tumour", "Other test"])
                with t_gene, st.form("gene_result", clear_on_submit=True, border=False):
                    gsel = st.multiselect("Gene or genes tested", gene_names(HPO_RELEASE), placeholder="Choose genes")
                    found = st.radio("Outcome", ["variant found", "no variant found"], horizontal=True, index=None)
                    c1, c2 = st.columns(2)
                    cls = c1.selectbox("Classification", onco_fu.CLASSES, index=None, placeholder="If a variant was found")
                    zyg = c2.selectbox("Zygosity", onco_fu.ZYGOSITY, index=0)
                    st.caption("A panel with no variant: choose all its genes and 'no variant found'. Only pathogenic "
                               "or likely pathogenic variants change the ranking.")
                    if st.form_submit_button("Update the diagnosis", type="primary", width="stretch"):
                        if not gsel or not found:
                            st.error("Choose the genes and the result first; nothing was changed.")
                        elif found == "variant found" and (len(gsel) != 1 or not cls):
                            st.error("For a variant, choose one gene and its classification (for example pathogenic); "
                                     "enter each variant on its own. Nothing was changed.")
                        else:
                            row = {"genes": gsel, "result": found, "classification": cls if found == "variant found" else "",
                                   "zygosity": zyg if found == "variant found" else ""}
                            if run(dict(spec, gene_results=(spec.get("gene_results") or []) + [row])):
                                st.rerun()
                with t_tumour, st.form("tumour_result", clear_on_submit=True, border=False):
                    combos = {f"{name}: {lab}": (k, lab) for k, (name, opts) in onco_fu.TUMOUR_TESTS.items()
                              for lab, _kind, _s in opts}
                    pick_ = st.selectbox("Tumour test and result", list(combos), index=None, placeholder="Choose a result")
                    st.caption("Results of tests on the tumour tissue. An abnormal result can meet a referral criterion; "
                               "it does not change the ranking.")
                    if st.form_submit_button("Update the diagnosis", type="primary", width="stretch"):
                        if not pick_:
                            st.error("Choose a result first; nothing was changed.")
                        else:
                            k, lab = combos[pick_]
                            kind, sent = onco_fu.tumour_sentence(k, lab)
                            row = {"test": k, "label": lab, "kind": kind, "sentence": sent}
                            if run(dict(spec, tumour_results=[x for x in spec.get("tumour_results") or []
                                                              if x["test"] != k] + [row])):
                                st.rerun()
                with t_other:
                    if offered:
                        with st.form("test_result", clear_on_submit=True, border=False):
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
                    else:
                        st.caption("No other suggested test for these diseases.")
            entered = spec.get("tests") or spec.get("gene_results") or spec.get("tumour_results") or a["genes"]
            if entered:
                with nc2, card("entered"):
                    st.markdown("<div class='sub' style='margin-top:0'>Results entered and what they did</div>",
                                unsafe_allow_html=True)
                    def entered_row(text, kind, i):
                        c1, c2 = st.columns([6, 1], vertical_alignment="center")
                        c1.markdown(text, unsafe_allow_html=True)
                        if c2.button("✕", key=f"rm-{kind}-{i}", help="Remove this result"):
                            rest = [y for j, y in enumerate(spec.get(kind) or []) if j != i]
                            if run(dict(spec, **{kind: rest})):
                                st.rerun()

                    for i, x in enumerate(a.get("gene_rows") or []):
                        what = (f"{x['classification']} variant" if x["classification"] else x["result"])
                        entered_row(f"**{', '.join(x['genes'])}**: {html.escape(what)}"
                                    + (f", {x['zygosity']}" if x.get("zygosity") else "")
                                    + f"<br><span class='small'>{html.escape(x['effect'])}.</span>", "gene_results", i)
                    for g in [g for g in a["genes"] if g not in {g for x in a.get("gene_rows") or [] for g in x["genes"]}]:
                        st.markdown(f"- **{g}**: pathogenic (entered with the findings)")
                    for i, x in enumerate(a.get("tumour_rows") or []):
                        entered_row(f"{html.escape(x['test'])}: {html.escape(x['result'])}"
                                    f"<br><span class='small'>{html.escape(x['effect'])}.</span>", "tumour_results", i)
                    for i, x in enumerate(spec.get("tests") or []):
                        entered_row(f"{html.escape(x['test'])}: {x['result']} <span class='small'>(recorded as "
                                    + ("present: " if x["result"] == "positive" else "absent: ")
                                    + html.escape(x["finding"].lower()) + ")</span>", "tests", i)
                    if st.button("Clear the results", width="stretch"):
                        ss.gene_demo = None
                        if run(dict(spec, tests=[], gene_results=[], tumour_results=[], genes=[])):
                            st.rerun()
            nc2.download_button("Download a summary for the chart", a["summary"] + "\n\nDecision support only, not a diagnosis. "
                               + time.strftime("Created %Y-%m-%d %H:%M") + "\n", width="stretch",
                               file_name=f"hoofbeats_oncology_{key}.txt", mime="text/plain")
    # back to step 2 to add or correct findings; the record is kept
    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
    bk, _gap = st.columns([1.2, 5])
    bk.button("Back to findings", key="results-back", width="stretch", on_click=nav, args=("clinical",))


def page_evidence():
    stepper("evidence")
    ev, spec = ss.get("evidence"), ss.get("spec") or {}
    st.button("Back to the diagnosis", on_click=nav, args=("results",))
    if not ev:
        st.info("Choose a piece of evidence on the diagnosis page.")
        return
    text = spec.get("note", "")
    st.title("Clinical note")
    st.markdown(f"Finding: **{html.escape(ev['title'])}**. The marked words are where it was read from.")
    i, q, w = text.find(ev["quote"]), ev["quote"], ev.get("words") or ""
    j = q.lower().find(w.lower()) if w else -1
    inner = (html.escape(q[:j]) + f"<mark>{html.escape(q[j:j + len(w)])}</mark>" + html.escape(q[j + len(w):])
             if j >= 0 else f"<mark>{html.escape(q)}</mark>")
    body = (html.escape(text[:i]) + f"<u>{inner}</u>" + html.escape(text[i + len(q):]) if i >= 0 else html.escape(text))
    st.markdown(f"<div class='doc'>{body}</div>", unsafe_allow_html=True)
    st.caption("Marked: the words this finding was read from; underlined: the rest of that sentence."
               if j >= 0 else "Marked: the sentence the system read this finding from.")


def top(cell):
    return cell.split(" (")[0]


METHOD = {"ranker": "Findings only", "combined": "Full ranking", "ranker + gene": "Findings + gene result",
          "combined + gene": "Full ranking + gene result",
          "combined, rank among syndromes only": "Counted among syndromes only",
          "combined, rank among syndrome families": "Counted by syndrome family"}
VERDICT_TONE = [("works", "ok"), ("failure", "bad")]


def ci(cell, unit="%"):
    """'26.1 (6.7 to 63.6)' as a value, its 95% interval and a small interval bar."""
    m = re.match(r"\s*([\d.]+)\s*\(([\d.]+) to ([\d.]+)\)", str(cell))
    if not m:
        return f"<div class='ci'><b>{html.escape(str(cell))}</b></div>"
    v, lo, hi = map(float, m.groups())
    return (f"<div class='ci'><b>{v:.0f}{unit}</b><span>{lo:.0f}–{hi:.0f}</span></div>"
            f"<div class='cibar'><i style='left:{lo:.1f}%;width:{hi - lo:.1f}%'></i><em style='left:{v:.1f}%'></em></div>")


def ranking_table(rows):
    main = [r for r in rows if not r[0].startswith("combined, ")]
    extra = [r for r in rows if r[0].startswith("combined, ")]
    body = "".join(f"<tr><td>{html.escape(METHOD.get(r[0], r[0]))}</td><td>{ci(r[1])}</td><td>{ci(r[2])}</td>"
                   f"<td>{ci(r[3], '')}</td></tr>" for r in main)
    if extra:
        body += "<tr class='grp'><td colspan='4'>Full ranking, counting only cancer syndromes</td></tr>" + "".join(
            f"<tr><td>{html.escape(METHOD.get(r[0], r[0]))}</td><td>{ci(r[1])}</td><td>{ci(r[2])}</td>"
            f"<td>{ci(r[3], '')}</td></tr>" for r in extra)
    return ("<table class='vt'><thead><tr><th>Ranking</th><th>Right disease first</th><th>In the first ten</th>"
            f"<th>MRR</th></tr></thead><tbody>{body}</tbody></table>")


def kpis(flag, control=None):
    f, both, one = dict(flag), "referral, tiers 1 and 2", "referral, tier 1 (a criterion)"
    sens, spec = number(f.get(f"{both}: sensitivity, CPS patients")), number(f.get(f"{both}: specificity, other tumour patients"))
    sens1 = number(f.get(f"{one}: sensitivity, CPS patients"))

    def rng(k):
        m = re.search(r"\(([\d.]+) to ([\d.]+)\)", f.get(k, ""))
        return f"95% interval {float(m.group(1)):.0f}–{float(m.group(2)):.0f}%" if m else ""

    def rng_inv(k):
        m = re.search(r"\(([\d.]+) to ([\d.]+)\)", f.get(k, ""))
        return f"95% interval {100 - float(m.group(2)):.0f}–{100 - float(m.group(1)):.0f}%" if m else ""
    tiles = []
    if sens is not None:
        tiles.append((f"{sens:.0f}%", "of syndrome patients reach Refer or Consider review",
                      rng(f"{both}: sensitivity, CPS patients")))
    if sens1 is not None:
        tiles.append((f"{sens1:.0f}%", "reach Refer (a published criterion)", rng(f"{one}: sensitivity, CPS patients")))
    if spec is not None:
        tiles.append((f"{100 - spec:.0f}%", "of other tumour patients are referred too (false referrals)",
                      rng_inv(f"{both}: specificity, other tumour patients")))
    if control and control.get("patients"):
        tiles.append((f"{100 * control['referred'] / control['patients']:.1f}%",
                      "of published patients without cancer are referred", f"{control['referred']} of {control['patients']}"))
    for k, size, label in [("causal gene in panel (top)", "median panel size (top)", "best-fit syndrome"),
                           ("causal gene in panel (families)", "median panel size (families)", "syndrome family")]:
        if number(f.get(k)) is not None:
            tiles.append((f"{number(f[k]):.0f}%", f"have the causal gene in the {label} panel",
                          f"median {f.get(size, '?')}" + (" · " + rng(k).replace("95% interval ", "") if rng(k) else "")))
    return "<div class='kpis'>" + "".join(f"<div class='kpi'><b>{v}</b><span>{l}</span><small>{s}</small></div>"
                                          for v, l, s in tiles) + "</div>"


def page_validation():
    stepper("validation")
    st.button("Back", on_click=nav, args=(ss.get("back_to", "patient"),))
    st.title("How well the cancer predisposition check works")
    ev = evaluation()
    if not ev:
        st.info("Run python -m onco evaluate to create results/evaluation.json.")
        return
    st.markdown("<p class='lede'>Tested on published patients from Phenopacket Store that were kept apart from tuning. "
                "Each patient's own paper is removed first, so the system cannot recognise the paper instead of the "
                "patient.</p>", unsafe_allow_html=True)

    st.markdown("<div class='sect'>Referral and genes to test</div>", unsafe_allow_html=True)
    st.markdown(kpis(ev.get("held referral") or {}, ev.get("control")), unsafe_allow_html=True)
    st.markdown("<div class='small' style='margin-top:6px'>Refer: a published criterion is met. Consider review: no "
                "criterion, but 85% or more of the probability is on syndromes. These patients come with findings only, "
                "so family history criteria and tumour results cannot fire here; the case-report notes test them. The "
                "level is a prompt to look closer, not a screening test.</div>", unsafe_allow_html=True)

    md = (ROOT / "results/evaluation.md").read_text(encoding="utf-8") if (ROOT / "results/evaluation.md").exists() else ""

    def size(k):
        n = re.search(rf"## {re.escape(k.replace('held ', 'held, ').replace('dev ', 'dev, '))} \((\d+) patients, (\d+) diseases\)", md)
        return (int(n.group(1)), int(n.group(2))) if n else None

    groups = [("cps", "Syndrome, no tumour yet", "Patients with a cancer predisposition syndrome who have no tumour yet."),
              ("cps + tumour", "Syndrome with a tumour", "Patients with a cancer predisposition syndrome and a tumour."),
              ("other + tumour", "Other rare disease with a tumour",
               "Patients with a tumour whose rare disease is not a cancer predisposition syndrome.")]

    def ranking_tabs(side):
        tabs = st.tabs([t + (f" ({size(f'{side} {k}')[0]})" if size(f"{side} {k}") else "") for k, t, _ in groups])
        for tab, (k, _, d) in zip(tabs, groups):
            with tab:
                n = size(f"{side} {k}")
                st.markdown(f"<div class='small' style='margin:0 0 8px 0'>{d}"
                            + (f" {n[0]} patients, {n[1]} diseases." if n else "") + "</div>"
                            + ranking_table(ev.get(f"{side} {k}") or []), unsafe_allow_html=True)

    st.markdown("<div class='sect'>Finding the right disease</div>", unsafe_allow_html=True)
    ranking_tabs("held")
    st.markdown("<div class='small' style='margin-top:6px'>Full ranking: findings, disease profiles and similar "
                "published patients. Bars show the 95% interval, the dot the value. MRR: mean reciprocal rank × 100."
                "</div>", unsafe_allow_html=True)

    st.markdown("<div class='sect'>Where it is weak</div>", unsafe_allow_html=True)
    tum = {r[0]: r for r in ev.get("held cps + tumour") or []}
    weak = []
    if "ranker" in tum and "combined" in tum and number(tum["combined"][1]) < number(tum["ranker"][1]):
        weak.append(("Patients who already have a tumour",
                     f"The full ranking puts the right syndrome first less often than the findings alone (Top-1 "
                     f"{number(top(tum['combined'][1])):.0f}% against {number(top(tum['ranker'][1])):.0f}%): similar published patients pull "
                     "towards other syndromes with the same tumour."))
    weak += [("One tumour rarely settles it", "Several syndromes share each tumour type. A gene result, the family "
              "history or more findings tell them apart."),
             ("Family history is approximate", "Without a pedigree, generations and sides of the family are not "
              "checked, and the false-flag rate of these criteria has not been measured."),
             ("Syndromes from a single paper", "They cannot be found once that paper is removed."),
             ("Published cases are not clinic notes", "They are richer and more typical than everyday notes, and the "
              "held-out side has few syndromes, so the intervals are wide. No results on clinic patients yet.")]
    st.markdown("<div class='weak'>" + "".join(f"<div><b>{html.escape(t)}</b>{html.escape(d)}</div>" for t, d in weak)
                + "</div>", unsafe_allow_html=True)

    st.markdown("<div class='sect'>Reviewed cases</div>", unsafe_allow_html=True)
    notes = {x["case"]: x for x in load_json(ROOT / "configs/demo_cases.json", {}).get("cases", [])}
    demo = load_json(ROOT / "results/demo.json", [])
    if not demo:
        st.info("The reviewed cases are not available on this server.")
    else:
        st.markdown("<div class='small' style='margin:-2px 0 10px 0'>Six held-out published patients. Rank of the "
                    "right syndrome among the rare diseases, from the curated findings with the patient's own papers "
                    "removed.</div>", unsafe_allow_html=True)
    for r in range(0, len(demo), 3):
        cols = st.columns(3)
        for col, c in zip(cols, demo[r:r + 3]):
            pmid = c["papers"][0].split(":")[-1] if c.get("papers") else ""
            rk = c.get("ranks") or {}
            x = notes.get(c["case"], {})
            verdict = x.get("verdict", c.get("verdict", ""))
            tone = next((t for w, t in VERDICT_TONE if verdict.lower().startswith(w)), "mid")
            name = ", ".join(t["name"] for t in c["truth"])
            ranks = "".join(f"<div><span>{l}</span><b>{'#' + str(rk[k]) if rk.get(k) else '–'}</b></div>"
                            for k, l in [("ranker", "Findings"), ("combined", "Full"), ("combined + gene", "Full + gene"),
                                         ("among syndrome families", "Family")])
            with col, card(f"case-{c['case']}"):
                st.markdown(f"<div class='case'><span class='vd {tone}'>{html.escape(verdict)}</span>"
                            f"<b title='{html.escape(name)}'>{html.escape(name.replace('/', ' / '))}</b>"
                            f"<div class='small'>{html.escape(', '.join(c.get('genes') or []))}"
                            + (f" · <a href='https://pubmed.ncbi.nlm.nih.gov/{pmid}/' target='_blank'>PMID {pmid}</a>" if pmid else "")
                            + f"</div><div class='ranks'>{ranks}</div></div>", unsafe_allow_html=True)
                if x.get("note"):
                    with st.popover("Read the review", width="stretch"):
                        st.markdown(f"**{name}** · {verdict}\n\n{x['note']}")

    with st.expander("Tuning side (used to set the system up)"):
        ranking_tabs("dev")
        st.markdown(kpis(ev.get("dev referral") or {}), unsafe_allow_html=True)


smart_launch()
warm_up()
{"patient": page_patient, "clinical": page_clinical, "results": page_results,
 "evidence": page_evidence, "validation": page_validation}.get(ss.page, page_patient)()
