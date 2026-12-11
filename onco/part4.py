"""Part 4 for oncology: evidence packs, template explanations and sentence checks.

Ported from hoofbeats grounding.py (Item, build_pack, template_trace, check_sentence V1-V6) and adapted to this
repo's Case (present / absent HPO lists) and LRRanker.contributions() dicts.
"""
from __future__ import annotations

import difflib
import math
import re
from dataclasses import dataclass
from functools import lru_cache

NEOPLASM = "HP:0002664"
SECTIONS = ("supports", "against", "expected_but_missing")
SECTION_ROLES = {"supports": {"for"}, "against": {"against"}, "expected_but_missing": {"missing"}}


@dataclass
class Item:
    id: str
    kind: str                # "patient" or "knowledge"
    text: str
    hpo_id: str | None = None
    status: str | None = None
    refs: tuple = ()
    role: str = ""          # for / against / missing (knowledge items)
    via: str = ""           # the broader HPO term a frequency belongs to, if not the finding itself
    freq: float | None = None
    lr: float | None = None


# ---------------- evidence pack
def patient_items(r, case) -> dict[str, Item]:
    """One P item per recorded finding (present and absent)."""
    items = {}
    for status, terms in (("present", r.terms(case)), ("absent", r.terms(case, absent=True))):
        for t in terms:
            pid = f"P{len(items) + 1}"
            quote = (case.meta or {}).get("quotes", {}).get(f"{t}|{status}", "")
            src = f" (note: \"{quote.strip()}\")" if quote else ""
            items[pid] = Item(pid, "patient", f"Patient: '{r.ont.name(t)}' is {status}{src}", t, status)
    return items


def verify(r, case, x, d, ex) -> tuple[bool, str]:
    """Re-check one contribution against the record and the knowledge base (port of model.verify_claim)."""
    terms = r.terms(case) if x["present"] else r.terms(case, absent=True)
    if x["term"] not in terms:
        return False, "finding not in patient record"
    if x["kb_term"] is None:
        return True, "no annotation cited"
    freq, refs, _ = r.implied(d, ex)
    if x["kb_term"] not in freq or x["freq"] is None or abs(freq[x["kb_term"]] - x["freq"]) > 1e-6:
        return False, "annotation or frequency not in knowledge base"
    if not set(x["refs"]) <= refs[x["kb_term"]]:
        return False, "reference does not support it"
    if x["refs"] and not set(x["refs"]) - ex:
        return False, "only the case's own paper supports it"     # other papers must still support the fact
    if x["present"] and x["kb_term"] not in r.ont.ancestors(x["term"]):
        return False, "patient term is not the cited term or a subtype of it"
    return True, "verified"


def knowledge_items(r, case, d, ex, start=1, k=6) -> dict[str, Item]:
    """One K item per verified contribution; a broader-term match names the broader term."""
    items, name, n = {}, r.db.names[d], start
    contribs = sorted(r.contributions(case, d, ex), key=lambda x: -abs(x["log_lr"]))
    for x in contribs[:k]:
        if abs(x["log_lr"]) < 0.1:
            continue
        ok, _ = verify(r, case, x, d, ex)
        if not ok:
            continue
        pt, lr, u = r.ont.name(x["term"]), math.exp(x["log_lr"]), x["kb_term"]
        via = u if u and u != x["term"] else ""
        if x["present"] and u and via:
            text = (f"Has '{pt}'; {name} shows '{r.ont.name(u)}', the broader HPO term it falls under, "
                    f"in ~{x['freq']:.0%} of cases. LR {lr:.2f}")
        elif x["present"] and u:
            text = f"Has '{pt}'; {name} shows this in ~{x['freq']:.0%} of cases. LR {lr:.2f}"
        elif x["present"]:
            text = f"Has '{pt}', not described for {name}. LR {lr:.2f}"
        elif u:
            text = f"Lacks '{pt}', which {name} shows in ~{x['freq']:.0%} of cases. LR {lr:.2f}"
        else:
            text = f"Lacks '{pt}', consistent with {name}. LR {lr:.2f}"
        kid = f"K{n}"
        items[kid] = Item(kid, "knowledge", text, x["term"], "present" if x["present"] else "absent",
                          tuple(sorted(set(x["refs"]) - ex)), "for" if x["log_lr"] > 0 else "against",
                          via, x["freq"], lr)
        n += 1
    return items


def known_terms(r, case) -> set[str]:
    known = set()
    for t in r.terms(case) + r.terms(case, absent=True):
        known |= set(r.ont.ancestors(t)) | set(r.ont.descendants(t))
    return known


def missing_items(r, case, d, ex, start, max_missing=3) -> dict[str, Item]:
    """Frequent features of d (>= 50%) the record does not mention in any form."""
    items, name, known, seen, n = {}, r.db.names[d], known_terms(r, case), set(), start
    cands = sorted(((a.freq, r.ont.resolve(a.hpo_id), a.refs) for a in r.db.annotations(d, ex)
                    if not a.negated and a.freq >= 0.5 and r.ont.resolve(a.hpo_id) not in known
                    and r.ont.resolve(a.hpo_id)), key=lambda x: (-x[0], r.ont.name(x[1])))
    for freq, t, refs in cands:
        if t in seen:
            continue
        seen.add(t)
        kid = f"K{n}"
        items[kid] = Item(kid, "knowledge", f"{name} shows '{r.ont.name(t)}' in ~{freq:.0%} of cases; "
                          "the patient record does not mention this finding.", t, None,
                          tuple(sorted(set(refs) - ex)), "missing", "", freq)
        n += 1
        if len(seen) >= max_missing:
            break
    return items


def build_pack(r, case, d, ex) -> dict[str, Item]:
    pack = patient_items(r, case)
    k = knowledge_items(r, case, d, ex)
    pack.update(k)
    pack.update(missing_items(r, case, d, ex, start=len(k) + 1))
    return pack


def template_trace(pack) -> dict[str, list[str]]:
    """Sentences written straight from the pack, each ending with the IDs it uses."""
    p_for = {(i.hpo_id, i.status): i.id for i in pack.values() if i.kind == "patient"}
    where = {"for": "supports", "against": "against", "missing": "expected_but_missing"}
    out = {s: [] for s in SECTIONS}
    for i in pack.values():
        if i.kind != "knowledge":
            continue
        pid = p_for.get((i.hpo_id, i.status))
        cite = f"[{pid}, {i.id}]" if pid and i.role != "missing" else f"[{i.id}]"
        out[where[i.role]].append(f"{i.text.rstrip('.')}. {cite}")
    return out


# ---------------- checks
NEGATION = re.compile(r"\b(no|not|absent|absence|lacks?|lacking|without|negative|denies|does not|did not|ruled out)\b",
                      re.I)
NOT_RECORDED = re.compile(r"\b(not mention|not recorded|not documented|not reported|no record)\w*", re.I)
CERTAINTY = re.compile(r"\b(proves?|confirm(s|ed|s the)?|diagnostic of|definitely|certainly|causes?|caused by|due to|"
                       r"because)\b", re.I)
# oncology: HPO frequencies are shares of published patients with a tumour type, not lifetime risks or penetrance
RISK = re.compile(r"\b(lifetime|penetrance|cumulative (risk|incidence)|risk of (developing|\d)|\d+% risk|"
                  r"develop(s|ed|ing)?|by age \d+)\b", re.I)
GENE = re.compile(r"\b[A-Z][A-Z0-9]{1,9}\b")
NUMBER = re.compile(r"\d+(?:\.\d+)?")


def cites(sentence):
    return [x for grp in re.findall(r"\[([^\]]*)\]", sentence) for x in re.findall(r"\b([PK]\d+)\b", grp)]


def strip_cites(sentence):
    return re.sub(r"\[[^\]]*\b[PK]\d+\b[^\]]*\]", "", sentence)


def names_of(r, t):
    if not t:
        return []
    t = r.ont.resolve(t) or t
    term = r.ont.terms.get(t)
    return [n.lower() for n in [r.ont.name(t), *(term.synonyms if term else [])] if n]


BROADER = re.compile(r"\bbroader (?:hpo )?term\b", re.I)


def repair(s, pack, r):
    """Fix slips that do not change what a sentence claims; returns (sentence, notes) or (s, []).
    1. a quoted finding name with a spelling slip ('Gingival fibmatosis') becomes the cited item's name;
    2. a cited patient item about another finding is replaced by the patient item for the finding the sentence names,
       when a cited knowledge item is about that finding;
    3. any other cited item whose finding the sentence does not name is dropped, if another citation remains.
    The repaired sentence is kept only if it then passes every check (check_trace)."""
    notes, ids = [], [i for i in cites(s) if i in pack]
    for q in re.findall(r"'([^']{8,})'", s):
        if any(q.lower() in names_of(r, t) for i in ids for t in (pack[i].hpo_id, pack[i].via)):
            continue
        best = max(((difflib.SequenceMatcher(None, q.lower(), r.ont.name(t).lower()).ratio(), r.ont.name(t))
                    for i in ids for t in (pack[i].hpo_id, pack[i].via) if t), default=(0, ""))
        if best[0] >= 0.9:
            s = s.replace(f"'{q}'", f"'{best[1]}'")
            notes.append(f"spelling: '{q}' -> '{best[1]}'")
    body = strip_cites(s).lower()
    unnamed = [i for i in ids if names_of(r, pack[i].hpo_id)
               and not any(nm in body for nm in names_of(r, pack[i].hpo_id) + names_of(r, pack[i].via))]
    # a patient item about another finding ('webbed neck [P2, K2]' with P2 'Short neck', K2 'Webbed neck') is
    # pointed at the patient item for the finding the sentence and its knowledge item are about, if there is one
    swap = {}
    for i in unnamed:
        if pack[i].kind != "patient":
            continue
        want = {pack[k].hpo_id for k in ids if pack[k].kind == "knowledge" and k not in unnamed}
        right = [x.id for x in pack.values() if x.kind == "patient" and x.hpo_id in want and x.id not in ids
                 and x.id not in swap.values() and any(nm in body for nm in names_of(r, x.hpo_id))]
        if right:
            swap[i] = right[0]
    if swap:
        s = re.sub(r"\[([^\]]*\b[PK]\d+\b[^\]]*)\]",
                   lambda m: "[" + ", ".join(swap.get(x.strip(), x.strip()) for x in m.group(1).split(",")) + "]", s)
        notes += [f"citation {a} -> {b} ({a} is '{r.ont.name(pack[a].hpo_id)}', the sentence is about "
                  f"'{r.ont.name(pack[b].hpo_id)}')" for a, b in swap.items()]
        unnamed = [i for i in unnamed if i not in swap]
    if unnamed and len(unnamed) < len(ids):
        def keep(m):
            left = [x.strip() for x in m.group(1).split(",") if x.strip() not in unnamed]
            return "[" + ", ".join(left) + "]" if left else ""
        s = re.sub(r"\[([^\]]*\b[PK]\d+\b[^\]]*)\]", keep, s)
        notes.append("dropped citation " + ", ".join(unnamed) + " (the sentence does not mention its finding)")
    return (s, notes) if notes else (s, [])


def negated(body, name):
    return re.search(NEGATION.pattern + r"(?:\W+\w+){0,3}?\W+" + re.escape(name), body, re.I) is not None


HEDGE = re.compile(r"\b(may|might|could|possibly|probably|likely)\s+(have|has|had|be|show|shows)\b", re.I)


def asserts_absent(body, name):
    # a plain statement that the patient does not have the finding ('X is absent', 'the patient does not have X');
    # 'the record does not mention X' is not one
    n = re.escape(name)
    return bool(re.search(n + r"\W+(?:is|was|are|were)\s+(?:absent|not present|negative)", body, re.I)
                or re.search(r"\bpatient\s+(?:does not have|did not have|lacks|has no)\W+(?:\w+\W+){0,2}?" + n, body, re.I))


def says_absent(body, name):
    n = re.escape(name)
    return bool(re.search(NEGATION.pattern + r"(?:\W+\w+){0,4}?\W+" + n, body, re.I)
                or re.search(n + r"\W+(?:is|was|are|were)\s+(?:absent|not present|negative)", body, re.I))


_NAMES = {}
_HPO_NAMES = {}


def _hpo_index(r):
    # every HPO label and synonym, lowercased -> term ids
    if id(r) not in _HPO_NAMES:
        idx = {}
        for t in r.ont.terms.values():
            for n in [t.name, *t.synonyms]:
                idx.setdefault(n.lower(), set()).add(t.id)
        _HPO_NAMES[id(r)] = idx
    return _HPO_NAMES[id(r)]


def uncited_findings(s, items, r):
    """Quoted finding names in the sentence that no cited item is about (its finding, its broader term, or a more
    general term of either): 'shows X in ~93% [K1 about X], supporting the presence of 'Y' [P2 about X]'."""
    covered = set()
    for i in items:
        for t in (i.hpo_id, i.via):
            if t:
                covered |= {t} | set(r.ont.ancestors(t))
    idx = _hpo_index(r)
    return [q for q in re.findall(r"'([^']{3,})'", strip_cites(s))
            if q.lower() in idx and not idx[q.lower()] & covered]


# phrases that use a finding's name as an ordinary word ('the broader term it falls under' is not 'Falls')
PLAIN_WORDS = re.compile(r"\bfall(?:s|ing)? under\b|\bbroader (?:hpo )?term\b", re.I)
_PHENO = {}


def _pheno_names(r):
    # names and synonyms (5+ letters) of phenotypic-abnormality terms -> term ids
    if id(r) not in _PHENO:
        idx = {}
        for t in r.ont.descendants("HP:0000118"):
            for n in names_of(r, t):
                if len(n) >= 5:
                    idx.setdefault(n, set()).add(t)
        _PHENO[id(r)] = idx
    return _PHENO[id(r)]


def unquoted_findings(s, items, r, disease_names=()):
    """Findings named without quotes that no cited item is about ('Webbed neck is present [P2]' when P2 is 'Short
    neck'; 'autism and seizures [P1]' when P1 is only 'Autism'). A name inside a longer covered name ('neck' inside
    'short neck') is part of it."""
    covered = set()
    for i in items:
        for t in (i.hpo_id, i.via):
            if t:
                covered |= {t} | set(r.ont.ancestors(t))
    body = PLAIN_WORDS.sub(" ", re.sub(r"'[^']*'", " ", strip_cites(s))).lower()
    for n in sorted(disease_names, key=len, reverse=True):
        body = body.replace(n.lower(), " ")
    idx, toks, hits = _pheno_names(r), [m.span() for m in re.finditer(r"[\w+/-]+", body)], []
    for i in range(len(toks)):
        for j in range(i, min(i + 10, len(toks))):
            n = body[toks[i][0]:toks[j][1]]
            if n in idx:
                hits.append((toks[i][0], toks[j][1], n, bool(idx[n] & covered)))
    ok = [(a, b) for a, b, _, c in hits if c]
    out = {n for a, b, n, c in hits if not c and not any(x <= a and b <= y and (x, y) != (a, b) for x, y in ok)}
    # a shorter name inside a longer uncovered name is reported as the longer one
    return sorted({n for n in out if not any(n != m and n in m for m in out)}, key=len, reverse=True)


def paired_patient(s, pack):
    """Patient items about the same finding as a cited knowledge item, for a sentence that cites no patient item:
    shown next to it so the reader sees the record and the fact together (they are not added to the sentence)."""
    ids = cites(s)
    if any(pack[i].kind == "patient" for i in ids if i in pack):
        return []
    terms = {pack[i].hpo_id for i in ids if i in pack and pack[i].kind == "knowledge" and pack[i].role != "missing"}
    return [x for x in pack.values() if x.kind == "patient" and x.hpo_id in terms]


def _disease_index(r):
    # knowledge-base disease names (8+ letters) that are not also HPO term names ('Pheochromocytoma',
    # 'Aplastic anemia' are findings here), indexed by first word
    if id(r) not in _NAMES:
        hpo = {n.lower() for t in r.ont.terms.values() for n in [t.name, *t.synonyms]}
        idx = {}
        for name in set(r.db.names.values()):
            low = name.lower()
            if len(low) >= 8 and low not in hpo:
                idx.setdefault(re.split(r"\W+", low)[0], set()).add(low)
        _NAMES[id(r)] = idx
    return _NAMES[id(r)]


def other_diseases(body, r, allowed):
    # disease names in the sentence other than the allowed ones; quoted findings ('...') are skipped
    allowed = {a.lower() for a in allowed}
    body = re.sub(r"'[^']*'", " ", body)
    idx, found = _disease_index(r), set()
    for m in re.finditer(r"\w+", body):
        for low in idx.get(m.group(0), ()):
            end = m.start() + len(low)
            if body.startswith(low, m.start()) and (end == len(body) or not body[end].isalnum()):
                if not any(low in a for a in allowed):     # a general name of this disease is fine, a subtype is not
                    found.add(low)
    return found


_TUMOURS = {}


def _tumour_names(r):
    # names and synonyms (6+ letters) of HPO neoplasm terms, for spotting a tumour no cited item covers
    if id(r) not in _TUMOURS:
        out = {}
        for t in r.ont.descendants(NEOPLASM) | {NEOPLASM}:
            for n in names_of(r, t):
                if len(n) >= 6:
                    out.setdefault(n, t)
        _TUMOURS[id(r)] = out
    return _TUMOURS[id(r)]


@lru_cache(maxsize=None)
def _tumour_pattern(n):
    return re.compile(r"(?<!\w)" + re.escape(n) + r"(?!\w)")


def unsupported_tumours(body, items, r, disease_names):
    # tumour types the sentence names that no cited item covers (its term, broader term, or their sub/supertypes)
    for n in sorted(disease_names, key=len, reverse=True):
        body = body.replace(n.lower(), " ")
    covered = set()
    for i in items:
        for t in (i.hpo_id, i.via):
            if t:
                covered |= {t} | set(r.ont.ancestors(t)) | set(r.ont.descendants(t))
    # a name that is not in the sentence at all cannot match, so skip it before the regex; each name's pattern is
    # compiled once (thousands of names overflow re's own cache, which made this the slowest check)
    hits = [(m.start(), m.end(), n, t) for n, t in _tumour_names(r).items() if n in body
            for m in _tumour_pattern(n).finditer(body)]
    ok = [(a, b) for a, b, _, t in hits if t in covered]
    # a name inside a covered name ('carcinoma' in 'adrenocortical carcinoma') is part of it, not a new tumour
    out = {n for a, b, n, t in hits if t not in covered and not any(x <= a and b <= y for x, y in ok)}
    return sorted(out, key=len, reverse=True)


def check_sentence(s, pack, r, case, disease_names=(), section=None, ex=frozenset(), genes=None, onco=True):
    """genes: the disease's genes (None skips the gene check); onco=False runs only the rare-disease checks V1-V6."""
    ids = cites(s)
    body = strip_cites(s).lower()
    # V1: cites something, and every cited ID is in this disease's pack
    if not ids:
        return {"ok": False, "reason": "V1: no citation"}
    missing = [i for i in ids if i not in pack]
    if missing:
        return {"ok": False, "reason": f"V1: {', '.join(missing)} not in the evidence"}
    items = [pack[i] for i in ids]
    # V7 (oncology): no cited item may rest on the case's own paper
    leaked = [i.id for i in items if set(i.refs) & ex] if onco else []
    if leaked:
        return {"ok": False, "reason": f"V7: {leaked[0]} cites the case's own paper"}
    # V5: each cited knowledge item belongs to the section the sentence is in
    if section in SECTION_ROLES:
        wrong = [i for i in items if i.kind == "knowledge" and i.role not in SECTION_ROLES[section]]
        if wrong:
            return {"ok": False, "reason": f"V5: {wrong[0].id} is '{wrong[0].role}' evidence, not '{section}'"}
    # V2: findings as recorded; negation tied to the finding; not recorded is not absent
    status_now = {**{t: "present" for t in r.terms(case)}, **{t: "absent" for t in r.terms(case, absent=True)}}
    for it in items:
        names = names_of(r, it.hpo_id)
        if it.kind == "patient":
            if status_now.get(it.hpo_id) != it.status:
                return {"ok": False, "reason": f"V2: {it.id} is no longer in the record as {it.status}"}
            if it.status == "absent" and not any(says_absent(body, n) for n in names):
                return {"ok": False, "reason": f"V2: {it.id} is absent but the sentence does not say so"}
            if it.status == "present" and any(negated(body, n) for n in names):
                return {"ok": False, "reason": f"V2: {it.id} is present but the sentence says it is not"}
        elif it.role == "missing" and not NOT_RECORDED.search(body):
            return {"ok": False, "reason": f"V2: {it.id} is not recorded, but the sentence does not say so"}
        elif it.role == "missing" and any(asserts_absent(body, n) for n in names):
            return {"ok": False, "reason": f"V2: {it.id} is only not recorded, but the sentence says it is absent"}
    # V3: names the finding of each cited item, and the broader term a cited frequency belongs to; no broader term
    # that no cited item gives ('Dyspnea, a broader HPO term that 'Dyspnea' falls under')
    if BROADER.search(body) and not any(i.via for i in items):
        return {"ok": False, "reason": "V3: claims a broader HPO term no cited item gives"}
    for it in items:
        names = names_of(r, it.hpo_id)
        # a name inside a longer finding name the sentence also cites ('rhabdoid tumor' inside 'atypical
        # teratoid/rhabdoid tumor') or inside the disease's name does not name this item's finding
        longer = {n for o in items if o.hpo_id != it.hpo_id for n in names_of(r, o.hpo_id)
                  if any(m in n and m != n for m in names)}
        named = body
        # a disease named like the finding ("Pulmonic stenosis") still names it, so only other disease names are
        # taken out of the sentence here
        for n in sorted(longer | {x.lower() for x in disease_names if x.lower() not in names}, key=len, reverse=True):
            named = named.replace(n, " ")
        if names and not any(n in named for n in names):
            return {"ok": False, "reason": f"V3: does not name the finding of {it.id}"}
        if it.via and "%" in body:
            # the broader term must be named apart from the finding's own name ('growth retardation' inside
            # 'intrauterine growth retardation' does not count)
            rest = body
            for n in sorted(names, key=len, reverse=True):
                rest = rest.replace(n, " ")
            if not any(re.search(r"(?<!\w)" + re.escape(n) + r"(?!\w)", rest) for n in names_of(r, it.via)):
                return {"ok": False, "reason": f"V3: drops the broader term '{r.ont.name(it.via)}' of {it.id}"}
    # ... and (oncology) every finding it quotes is one a cited item is about
    extra = uncited_findings(s, items, r) if onco else []
    if extra:
        return {"ok": False, "reason": f"V3: names '{extra[0]}', which no cited item is about"}
    extra = unquoted_findings(s, items, r, disease_names) if onco else []
    if extra:
        return {"ok": False, "reason": f"V3: names '{extra[0]}', which no cited item is about"}
    # V4: numbers match by kind (percentages are cited frequencies, LRs are cited LRs)
    pct = {f"{i.freq:.0%}"[:-1] for i in items if i.freq is not None}
    lrs = {f"{i.lr:.2f}" for i in items if i.lr is not None}
    for m in re.finditer(r"(\d+(?:\.\d+)?)%", body):
        if m.group(1) not in pct:
            return {"ok": False, "reason": f"V4: {m.group(1)}% is not a cited frequency"}
    for m in re.finditer(r"\b(?:lr|likelihood ratio)\s*(\d+(?:\.\d+)?)", body):
        if m.group(1) not in lrs:
            return {"ok": False, "reason": f"V4: LR {m.group(1)} is not a cited likelihood ratio"}
    allowed = set(NUMBER.findall(" ".join(i.text for i in items) + " " + " ".join(disease_names)))
    rest = re.sub(r"(\d+(?:\.\d+)?)%|\b(?:lr|likelihood ratio)\s*\d+(?:\.\d+)?", " ", body)
    for num in NUMBER.findall(rest):
        if num not in allowed:
            return {"ok": False, "reason": f"V4: {num} is not in the cited evidence"}
    # V6: no certainty, causal or risk wording, no guess about the patient; no other disease; a link between a finding
    # and the disease needs a knowledge item ('X, which is a feature of D [P3]' cites only the patient)
    # the disease's own name is not the sentence's claim: "... due to ADA deficiency" in a name is not causal wording
    plain = body
    for n in sorted((x.lower() for x in disease_names), key=len, reverse=True):
        plain = plain.replace(n, " ")
    m = CERTAINTY.search(plain) or HEDGE.search(plain)
    if m:
        return {"ok": False, "reason": f"V6: claims more than the evidence ('{m.group(0)}')"}
    if not any(i.kind == "knowledge" for i in items) and any(n.lower() in body for n in disease_names):
        return {"ok": False, "reason": "V6: links a finding to the disease without citing knowledge evidence"}
    others = other_diseases(body, r, disease_names)
    if others:
        return {"ok": False, "reason": f"V6: names another disease ({sorted(others)[0]})"}
    if onco:
        m = RISK.search(plain)
        if m:
            return {"ok": False, "reason": f"V6: states a risk the evidence does not give ('{m.group(0)}')"}
        tum = unsupported_tumours(body, items, r, disease_names)
        if tum:
            return {"ok": False, "reason": f"V6: names a tumour no cited item covers ('{tum[0]}')"}
        # V8: a gene symbol must be one of this disease's genes
        if genes is not None:
            # symbols inside quoted findings ('Decreased total CD4+ T cell proportion') or cited text are not claims
            plain = re.sub(r"'[^']*'", " ", strip_cites(s))
            cited = set(GENE.findall(" ".join(i.text for i in items)))
            said = {g for g in GENE.findall(plain) if g in r.db.gene_diseases and g not in cited}
            bad = sorted(said - set(genes))
            if bad:
                return {"ok": False, "reason": f"V8: {bad[0]} is not a gene of this disease"}
    kinds = {i.kind for i in items}
    grade = "Verified" if kinds == {"patient", "knowledge"} else "KB only" if kinds == {"knowledge"} else "Patient only"
    sources = sorted({"paper" if x.startswith("PMID") else "database entry" for i in items for x in i.refs})
    return {"ok": True, "grade": grade, "sources": sources, "reason": ""}


def check_trace(trace, pack, r, case, disease_names=(), ex=frozenset(), genes=None):
    kept, removed = {s: [] for s in trace}, []
    for sec, sents in trace.items():
        for s in sents:
            res = check_sentence(s, pack, r, case, disease_names, section=sec, ex=ex, genes=genes)
            fixed, notes = (s, []) if res["ok"] else repair(s, pack, r)
            if notes:
                again = check_sentence(fixed, pack, r, case, disease_names, section=sec, ex=ex, genes=genes)
                if again["ok"]:
                    res, s = dict(again, repaired=notes), fixed
            if res["ok"]:
                kept[sec].append({"text": s, "grade": res["grade"], "sources": res["sources"],
                                  "repaired": res.get("repaired", []),
                                  "evidence": [{"id": i, "text": pack[i].text, "refs": list(pack[i].refs)}
                                               for i in cites(s) if i in pack],
                                  "paired": [{"id": x.id, "text": x.text, "refs": list(x.refs)}
                                             for x in paired_patient(s, pack)]})
            else:
                removed.append({"section": sec, "text": s, "reason": res["reason"]})
    return kept, removed


def explain(r, case, d, ex, trace=None):
    """Evidence pack, explanation (template unless a trace is given) and checked sentences for one disease."""
    pack = build_pack(r, case, d, ex)
    trace = trace or template_trace(pack)
    kept, removed = check_trace(trace, pack, r, case, [r.db.names[d]], ex, sorted(r.db.disease_genes.get(d, ())))
    return {"disease": d, "name": r.db.names[d], "pack": {k: v.__dict__ for k, v in pack.items()},
            "kept": kept, "removed": removed}
