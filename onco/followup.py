"""Follow-up for cancer predisposition: entering germline and tumour results, what each one does, the status of each
disease, and the next steps in the order a community clinic would take them.

Germline results (one gene or a negative panel):
  pathogenic / likely pathogenic  the gene is added to the case: its diseases rank first (onco.engine GENE_LR). The
                                  disease it confirms is the best-ranked one whose inheritance fits the zygosity
                                  (hoofbeats.followup.statuses); the others of that gene "fit less".
  uncertain significance (VUS)    recorded, never used: ACMG/AMP variants of uncertain significance should not guide
                                  care (Richards et al., Genet Med 2015, PMID 25741868); about a quarter are
                                  reclassified within years, most of them downgraded (Mersch et al., JAMA 2018,
                                  PMC6233618)
  likely benign / benign          recorded, never used
  no variant found                the genes' diseases 10x less likely (onco.ranker GENE_NEG_LR): lowered, not ruled
                                  out. A negative result is uninformative unless a relative's known variant was tested
                                  (NCI genetic testing fact sheet; true negative vs uninformative negative)
Tumour results (hoofbeats.markers TISSUE_TESTS): an abnormal result is written into the note as a sentence the tumour
result reader (onco.markers) reads, so it is a referral criterion with its germline share and genes; a normal one
is recorded. Neither changes the ranking (onco.engine USE_MARKERS).
"""
from __future__ import annotations

import re

CAUSAL = {"pathogenic", "likely pathogenic"}
CLASSES = ["pathogenic", "likely pathogenic", "uncertain significance (VUS)", "likely benign", "benign"]
ZYGOSITY = ["not stated", "heterozygous", "homozygous", "compound heterozygous", "hemizygous"]

# Tumour tests and their results. Each result is (label, kind, sentence written into the note). The sentences use
# the words the tumour result reader looks for (onco.markers.MARKERS, SPORADIC, NOT_SPORADIC)
TUMOUR_TESTS = {
    "mmr": ("Mismatch repair immunohistochemistry or MSI (tumour)", [
        ("Loss of MLH1 and PMS2", "abnormal", "Tumour immunohistochemistry showed loss of MLH1 and PMS2 expression."),
        ("Loss of MSH2 and MSH6", "abnormal", "Tumour immunohistochemistry showed loss of MSH2 and MSH6 expression."),
        ("Isolated loss of MSH6", "abnormal", "Tumour immunohistochemistry showed isolated loss of MSH6 expression."),
        ("Isolated loss of PMS2", "abnormal", "Tumour immunohistochemistry showed isolated loss of PMS2 expression."),
        ("MSI-high", "abnormal", "Tumour microsatellite instability testing: MSI-H."),
        ("All four proteins retained", "normal",
         "Tumour mismatch repair immunohistochemistry: MLH1, MSH2, MSH6 and PMS2 expression retained."),
        ("Microsatellite stable", "normal", "Tumour microsatellite instability testing: microsatellite stable."),
    ]),
    "mlh1_methylation": ("MLH1 promoter methylation (tumour)", [
        ("Methylated", "abnormal", "MLH1 promoter hypermethylation was detected in the tumour."),
        ("Not methylated", "normal", "No MLH1 promoter hypermethylation in the tumour (unmethylated MLH1)."),
    ]),
    "braf": ("BRAF V600E (tumour)", [
        ("BRAF V600E present", "abnormal", "BRAF V600E was detected in the tumour."),
        ("BRAF V600E absent", "normal", "BRAF V600E not detected in the tumour (BRAF wild-type)."),
    ]),
    "sdhb": ("SDHB immunohistochemistry (tumour)", [
        ("SDHB lost", "abnormal", "Tumour immunohistochemistry showed loss of SDHB expression."),
        ("SDHB retained", "normal", "Tumour immunohistochemistry: SDHB expression retained."),
    ]),
    "smarcb1": ("INI1 (SMARCB1) immunohistochemistry (tumour)", [
        ("INI1 lost", "abnormal", "Tumour immunohistochemistry showed loss of INI1 expression."),
        ("INI1 retained", "normal", "Tumour immunohistochemistry: INI1 expression retained."),
    ]),
    "smarca4": ("BRG1 (SMARCA4) immunohistochemistry (tumour)", [
        ("BRG1 lost", "abnormal", "Tumour immunohistochemistry showed loss of BRG1 expression."),
        ("BRG1 retained", "normal", "Tumour immunohistochemistry: BRG1 expression retained."),
    ]),
    "dicer1": ("DICER1 sequencing (tumour)", [
        ("RNase IIIb hotspot variant", "abnormal", "Tumour sequencing found a DICER1 RNase IIIb hotspot variant."),
        ("No hotspot variant", "normal", "No DICER1 hotspot variant was found in the tumour."),
    ]),
}
# what an abnormal tumour result means for the next step (hoofbeats.markers TISSUE_TESTS "next", mmr_next)
SPORADIC_FIRST = {"mlh1_methylation": "methylation explains most MLH1 loss in colorectal and endometrial cancer, so "
                                      "germline testing is less likely to find a variant (it is still offered if the "
                                      "family history is strong)",
                  "braf": "BRAF V600E points to a sporadic colorectal cancer with MLH1 loss"}


def tumour_sentence(test: str, label: str) -> tuple[str, str] | None:
    """(kind, sentence for the note) of one tumour result."""
    for lab, kind, sent in TUMOUR_TESTS.get(test, ("", []))[1]:
        if lab == label:
            return kind, sent
    return None


def gene_effects(results: list[dict]) -> tuple[list[str], list[str], list[dict]]:
    """(genes with a causal variant, genes tested negative, one row per result saying what it did)."""
    causal, negative, rows = [], [], []
    for x in results:
        genes = [g.strip().upper() for g in x.get("genes") or [] if g.strip()]
        found = x.get("result") != "no variant found"
        cls = (x.get("classification") or "").lower()
        row = {"genes": genes, "result": x.get("result"), "classification": cls if found else "",
               "zygosity": x.get("zygosity") if x.get("zygosity") not in (None, "", "not stated") else None}
        if not found:
            negative += [g for g in genes if g not in negative]
            row["effect"] = (f"no causal variant in {', '.join(genes)}: their diseases counted 10x less likely. An "
                             "uninformative negative (no known familial variant was tested): it lowers, but does not "
                             "rule out, an inherited cause")
        elif cls in CAUSAL:
            causal += [g for g in genes if g not in causal]
            row["effect"] = f"{cls} variant: {', '.join(genes)} added to the ranking"
        elif cls.startswith("uncertain"):
            row["effect"] = ("variant of uncertain significance: not used. A VUS should not change care; about a "
                             "quarter are reclassified later, most to benign, so ask the laboratory to report any "
                             "reclassification")
        else:
            row["effect"] = f"{cls or 'unclassified'} variant: not used (only pathogenic or likely pathogenic counts)"
        rows.append(row)
    both = [g for g in causal if g in negative]
    for row in rows:
        clash = [g for g in row["genes"] if g in both]
        if clash:
            row["conflict"] = clash
            row["effect"] += (f". Conflicts with another result for {', '.join(clash)}: check both reports; the "
                              "disease-causing variant is kept")
    return causal, [g for g in negative if g not in causal], rows


def statuses(a: dict, rows: list[dict], wk) -> list[dict]:
    """The parent repo's statuses (confirmed / same gene, fits less / not yet confirmed) for the diseases shown, from
    the germline results; zygosity picks the disease (hoofbeats.followup.fits_zygosity)."""
    if wk is None:
        return []
    from hoofbeats.followup import statuses as hb_statuses
    zyg = {"heterozygous": "heterozygous", "hemizygous": "heterozygous", "homozygous": "homozygous",
           "compound heterozygous": "compound heterozygous"}
    hrows = [{"genes": x["genes"], "kind": "positive", "classification": x["classification"], "matched": "GENE:" +
              ",".join(x["genes"]), "zygosity": "biallelic" if "homozyg" in (x["zygosity"] or "") or "compound" in
              (x["zygosity"] or "") else zyg.get(x["zygosity"] or "")} for x in rows if x["classification"] in CAUSAL]
    if not hrows:
        return []
    # the ranking with the reported gene first (assess's after_gene), then the full ranking without it
    probs = {d["id"]: d["probability"] for d in a["combined"]}
    shown = list({d["id"]: d for d in (a.get("after_gene") or []) + a["combined"]}.values())
    after = {"top": [{"id": d["id"], "name": d["name"]} for d in shown], "tests": {}}
    out = [{k: v for k, v in x.items() if k != "next_tests"} for x in hb_statuses(wk, {}, after, hrows, probs)]
    # "allelic disease": another disease of the same gene that fits the result's inheritance as well. Then the variant
    # supports both, and only the findings or the variant itself (the laboratory report) tell them apart
    for x in out:
        if x["status"] != "confirmed":
            continue
        tied = [y for y in out if y["status"] == "same gene, fits less" and "(allelic disease)" in (y.get("why") or "")
                and any(re.search(rf"\bvariant in [^,]*\b{re.escape(g)}\b", y["why"]) for g in x.get("genes") or [])]
        if tied:
            x["tied"] = [y["name"] for y in tied]
            x["why"] += ("; " + ", ".join(x["tied"]) + (" are" if len(tied) > 1 else " is") + " caused by the same gene with the same inheritance, so the "
                         "variant alone does not tell them apart: of these it has the highest probability from the "
                         "findings, and the laboratory report (which change it is) decides")
            for y in tied:
                y["status"], y["why"] = "also fits the variant", (
                    f"also caused by {', '.join(x.get('genes') or [])} with the same inheritance; a lower probability "
                    f"from the findings than {x['name']}, and the laboratory report decides")
    return out


def surveillance(genes, sex=None, age=None) -> list[dict]:
    try:
        from hoofbeats.followup import surveillance as hb_surveillance
    except ImportError:
        return []
    return hb_surveillance(genes, sex, age)


def tumour_steps(text: str, done: set[str], note: str | None = None) -> list[dict]:
    """Tumour tests to ask pathology for: the parent repo's (a tumour of their kind in the note, test not named),
    plus MLH1 methylation or BRAF after MLH1 loss. note: the clinician's note alone, so that a tumour read from the
    findings list is not said to be named in a note (None: all of text is the note)."""
    try:
        from hoofbeats.markers import TISSUE_TESTS, mmr_next, tissue_tests
    except ImportError:
        return []
    out = []
    in_note = {y["marker"] for y in tissue_tests(note)} if note else set()
    for x in tissue_tests(text):
        if x["marker"] in done:
            continue
        spec = next(t for t in TISSUE_TESTS if t["key"] == x["marker"])
        said = ("the note names" if note is None or x["marker"] in in_note else "the findings include") + \
            f" a {x['tumour']} tumour"
        out.append({"kind": "tumour", "key": x["marker"], "test": x["test"], "who": "pathology, on the stored tumour block",
                    "why": (f"{said}. If abnormal, about {x['p_inherited_if_abnormal']:.0%} "
                            f"have an inherited cause ({', '.join(x['families'])}; {x['source']})"
                            if x.get("p_inherited_if_abnormal") else said),
                    "next": spec["next"], "effort": 1})
    mlh1 = re.search(r"loss of MLH1|MLH1 and PMS2|MLH1/PMS2", text or "", re.I)
    if mlh1 and not done & {"mlh1_methylation", "braf"} and not re.search(r"methylat|BRAF", text or "", re.I):
        out.append({"kind": "tumour", "key": "mlh1_methylation", "test": "MLH1 promoter methylation (or BRAF V600E in "
                    "colorectal cancer) on the tumour", "who": "pathology, on the stored tumour block",
                    "why": "MLH1 loss is usually sporadic (promoter methylation); this test tells the two apart",
                    "next": mmr_next("MLH1") or "", "effort": 1})
    return out


def next_steps(a: dict, spec: dict) -> list[dict]:
    """The next steps, in order: tumour tests, the germline decision, then what a germline result means (cascade
    testing and surveillance, or how to read a negative or VUS)."""
    kinds = [t["term"] for t in a.get("present") or [] if t.get("tumour") and t.get("reliability", 1.0) >= 1.0]
    text = "\n".join([spec.get("note") or ""] + ([f"Tumours recorded: {', '.join(kinds)}."] if kinds else [])
                     + [x.get("sentence", "") for x in spec.get("tumour_results") or []])
    done = {x["test"] for x in spec.get("tumour_results") or []}
    fl, genes_res = a["flag"], spec.get("gene_results") or []
    causal = [g for x in a.get("gene_rows") or [] if x["classification"] in CAUSAL for g in x["genes"]]
    # a tumour test looks for a germline cause; once one is reported it no longer changes what to do next
    steps = [] if causal else tumour_steps(text, done, note=spec.get("note") or "")
    vus = [g for x in a.get("gene_rows") or [] if x["classification"].startswith("uncertain") for g in x["genes"]]
    negative = a.get("genes_negative") or []
    lead = [g for s in (a.get("syndromes") or [])[:1] for g in s.get("genes_by_member") or s["genes"] if g in a["panel"]]
    if causal:
        confirmed = [x for x in a.get("followup_status") or [] if x["status"] == "confirmed"]
        steps.append({"kind": "germline", "test": "Genetic counselling and testing of relatives for the same variant",
                      "who": "genetics service",
                      "why": (f"a {', '.join(causal)} variant was reported"
                              + (f" and fits {or_list([confirmed[0]['name']] + list(confirmed[0].get('tied') or []))}" if confirmed else "")
                              + ". First-degree relatives can be tested for this one variant; a negative result in them "
                                "is then a true negative"), "effort": 2})
    elif fl.get("tier") in ("criteria", "pattern") and not genes_res:
        genes = lead + [g for g in a["panel"] if g not in lead]
        steps.append({"kind": "germline", "test": "Germline multigene panel" + (f" ({', '.join(genes[:6])}"
                      + (f" and {len(genes) - 6} more" if len(genes) > 6 else "") + ")" if genes else ""),
                      "genes": genes,
                      "who": "a genetics service, or the treating clinician with pre-test counselling",
                      "why": ("a published testing criterion is met" if fl["tier"] == "criteria" else
                              "no criterion is met, but most of the probability is on cancer predisposition syndromes")
                             + (". Can be sent at the same time as the tumour test" if steps else ""), "effort": 3})
    if negative and not causal:
        steps.append({"kind": "germline", "test": "Read the negative panel as uninformative",
                      "who": "genetics service",
                      "why": f"no causal variant in {', '.join(negative)}. Manage on the personal and family history; if "
                             "suspicion stays high, ask about deletion/duplication or RNA analysis and genes not on the "
                             "panel, and retest if the family history changes", "effort": 2})
    if vus and not causal:
        steps.append({"kind": "germline", "test": "Do not act on the variant of uncertain significance",
                      "who": "the ordering clinician", "why": f"VUS in {', '.join(vus)}: manage on the personal and family "
                      "history, and ask the laboratory to report a reclassification", "effort": 1})
    return steps


def or_list(names: list) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " or " + names[-1]


def annotate(a: dict, spec: dict, wk=None) -> dict:
    """Add the follow-up to an assessment: what each germline result did, the disease statuses, surveillance after a
    confirmed syndrome, what each tumour result did, and the next steps."""
    causal, negative, rows = gene_effects(spec.get("gene_results") or [])
    a["gene_rows"] = rows
    a["followup_status"] = statuses(a, rows, wk)
    first = {x["id"] for x in a["followup_status"] if x["status"] == "confirmed"}
    also = {x["id"] for x in a["followup_status"] if x["status"] == "also fits the variant"}
    conf = first | also                       # the confirmed disease, then those the variant fits equally well
    was = [d["id"] for d in a["combined"]]
    a["combined"] = ([d for d in a["combined"] if d["id"] in first] + [d for d in a["combined"] if d["id"] in also]
                     + [d for d in a["combined"] if d["id"] not in conf])
    for i, d in enumerate(a["combined"]):     # app rule: the confirmed disease goes first; "lifted" = its old place
        if d["id"] in conf and was.index(d["id"]) > i:
            d["lifted"] = was.index(d["id"]) + 1
    age = re.search(r"\d+(?:\.\d+)?", str(a["meta"].get("age") or spec.get("age") or ""))
    for x in a["followup_status"]:
        if x["status"] == "confirmed":
            x["surveillance"] = surveillance(x.get("genes") or [], (a["meta"].get("sex") or spec.get("sex") or "").lower(),
                                             float(age.group()) if age else None)
    a["tumour_rows"] = []
    for x in spec.get("tumour_results") or []:
        name = TUMOUR_TESTS.get(x["test"], (x["test"], []))[0]
        if x["kind"] == "abnormal":
            hit = next((m for m in a["flag"].get("markers") or [] if x["sentence"][:40] in m.get("evidence", "")
                        or m["evidence"][:40] in x["sentence"]), None)
            eff = (f"abnormal: a referral criterion ({', '.join(hit['families'])}; about {hit['p']:.0%} of such tumours "
                   "are germline)" if hit else
                   SPORADIC_FIRST.get(x["test"], "abnormal: recorded; it points to germline testing of the matching genes"))
            if x["test"] in SPORADIC_FIRST:
                eff = "abnormal: " + SPORADIC_FIRST[x["test"]]
        else:
            eff = ("normal: an inherited cause through this pathway is less likely, not ruled out (immunohistochemistry "
                   "misses some mismatch repair deficiency)" if x["test"] == "mmr" else
                   "normal: makes a germline cause through this pathway less likely, not ruled out"
                   if x["test"] not in SPORADIC_FIRST else
                   "normal: no sporadic explanation found, so a germline cause stays possible")
        a["tumour_rows"].append({"test": name, "result": x["label"], "effect": eff})
    a["next_steps"] = next_steps(a, spec)
    return a
