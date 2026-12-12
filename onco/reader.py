"""Clinical text -> patient case, using the hoofbeats Stage 1 rules reader (imported, not copied).

The main hoofbeats repo must be checked out next to this one (../hoofbeats), or its path set in HOOFBEATS_PATH.
Findings keep their status and the sentence they were read from; relatives are read with their degree, side and
age where the note gives them (otherwise family-history findings count as one relative of unknown degree); uncertain
ones are shown but not scored. Tumour results are read from the note too.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from .markers import read as tumour_markers
from .predisposition import relatives_from_text
from .ranker import Case

_EXT = {}


def _hoofbeats():
    path = Path(os.environ.get("HOOFBEATS_PATH", Path(__file__).resolve().parents[1]))   # this repo (built on hoofbeats)
    if not (path / "hoofbeats" / "data.py").exists():
        raise SystemExit(f"hoofbeats repo not found at {path}: clone it next to this repo or set HOOFBEATS_PATH")
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
    from hoofbeats.data import Extractor
    from hoofbeats.model import Ontology
    return Extractor, Ontology


def version() -> str:
    """Changes whenever the reader's code or word lists change (this file, onco/*.tsv, the parent reader and its
    resources), so a server keeps no result read with an older reader."""
    import hashlib
    root = Path(__file__).resolve().parents[1]
    files = [Path(__file__), *sorted(Path(__file__).parent.glob("*.tsv")), root / "hoofbeats" / "data.py",
             *sorted((root / "hoofbeats" / "resources").glob("*.tsv"))]
    sig = [(f.name, f.stat().st_size, f.stat().st_mtime_ns) for f in files if f.exists()]
    return hashlib.sha1(repr(sig).encode()).hexdigest()[:12] + ("" if os.environ.get("ONCO_SYNONYMS") != "0" else "-0")


def extractor(obo="data/kb/hp.obo"):
    key = (obo, version())
    if key not in _EXT:
        Extractor, Ontology = _hoofbeats()
        ont = Ontology(obo)
        for h, phrase in onco_synonyms():           # the oncology layer's own synonyms (onco/tumour_synonyms.tsv)
            t = ont.terms.get(ont.resolve(h) or "")
            if t is not None and phrase not in t.synonyms:
                t.synonyms.append(phrase)
        _EXT.clear()                                # an older reader is not kept
        _EXT[key] = Extractor(ont)
    return _EXT[key]


def onco_synonyms() -> list[tuple[str, str]]:
    if os.environ.get("ONCO_SYNONYMS") == "0":     # the reader as before these synonyms (for before/after runs)
        return []
    rows = [l.split("\t") for l in (Path(__file__).with_name("tumour_synonyms.tsv")).read_text().splitlines()
            if l.strip() and not l.startswith("#")]
    return [(r[0].strip(), r[1].strip()) for r in rows[1:] if len(r) > 1]


AGE = re.compile(r"\b(\d{1,3})[- ](?:year|yr)s?[- ]old\b|\baged (\d{1,3})\b|\bat (?:the )?age (?:of )?(\d{1,3})\b|"
                 r"\bat (\d{1,3}) (?:years|yrs)\b", re.I)
RELATIVE = re.compile(r"\b(mother|father|parents?|sisters?|brothers?|siblings?|daughters?|sons?|aunts?|uncles?|"
                      r"cousins?|grand\w+|nieces?|nephews?|twins?|relatives?|family)\b", re.I)


def finding_ages(text: str, words: dict) -> dict:
    # the patient's age at each finding: an age in the finding's own sentence, else the latest age stated before it
    # (case reports narrate "at age 29 ... biopsy showed carcinoma"). Sentences about relatives do not set the age
    sents = [(m.start(), m.group()) for m in re.finditer(r"[^.!?]+[.!?]?", text)]
    marks = []
    for start, sent in sents:
        if RELATIVE.search(sent):
            continue
        for m in AGE.finditer(sent):
            a = int(next(g for g in m.groups() if g))
            if a <= 110:
                marks.append((start, start + len(sent), start + m.start(), a))
    out = {}
    for key, w in words.items():
        hpo, st = key.split("|", 1)
        if st != "present" or not w or hpo in out:
            continue
        pos = text.find(w)
        if pos < 0:
            continue
        same = [m for m in marks if m[0] <= pos < m[1]]
        before = [m for m in marks if m[2] <= pos]
        if same:
            out[hpo] = min(same, key=lambda m: abs(m[2] - pos))[3]
        elif before:
            out[hpo] = before[-1][3]
    return out


def case_from_text(text: str, case_id="note", meta=None, obo="data/kb/hp.obo") -> Case:
    """Read a note; return a Case whose meta keeps each finding's source sentence (quotes), the exact words it was
    read from (words) and its status."""
    ext = extractor(obo)
    found = ext.findings(text, source="note")
    by = {"present": [], "absent": [], "family": [], "uncertain": []}
    quotes, words = {}, {}
    for f in found:
        st = f.status.value
        by.setdefault(st, []).append(f.hpo_id)
        quotes[f"{f.hpo_id}|{st}"] = f.evidence
    # the exact words each finding was read from (a sentence can hold several findings: 'autism and seizures')
    for m in ext.mentions(text):
        words.setdefault(f"{m.hpo_id}|{m.status.value}", m.quote)
    name = extractor(obo).ont.name
    fam = list(dict.fromkeys(by["family"]))
    meta = {**(meta or {}), "source": "note", "quotes": quotes, "words": words,
            "family_findings": [name(t) for t in fam], "uncertain_findings": [name(t) for t in by["uncertain"]],
            "relatives": relatives_from_text(text) or (
                [{"relative": "", "degree": None, "sibling": False, "terms": fam, "age": None}] if fam else []),
            "markers": tumour_markers(text), "finding_ages": finding_ages(text, words), "text": text}
    return Case(case_id, list(dict.fromkeys(by["present"])), list(dict.fromkeys(by["absent"])), meta=meta)
