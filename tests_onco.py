import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np

from onco.cases import from_phenopacket, from_profile
from onco.cps import CPS, family
from onco.kb import AnnotationDB, Ontology, parse_frequency
from onco.ranker import Case, LRRanker, gold_rank

OBO = """format-version: 1.2
data-version: test

[Term]
id: HP:0000001
name: All

[Term]
id: HP:0000118
name: Phenotypic abnormality
is_a: HP:0000001

[Term]
id: HP:0002664
name: Neoplasm
is_a: HP:0000118

[Term]
id: HP:0100006
name: Neoplasm of the central nervous system
synonym: "CNS tumour" EXACT []
is_a: HP:0002664

[Term]
id: HP:0001250
name: Seizure
is_a: HP:0000118

[Term]
id: HP:0000098
name: Tall stature
is_a: HP:0000118
alt_id: HP:0099999
"""
HEAD = "#version: test\ndatabase_id\tdisease_name\tqualifier\thpo_id\treference\tevidence\tonset\tfrequency\tsex\tmodifier\taspect\tbiocuration\n"
ROWS = [("OMIM:1", "Tumor predisposition syndrome 1", "HP:0100006", "PMID:1", "HP:0040281"),
        ("OMIM:1", "Tumor predisposition syndrome 1", "HP:0001250", "PMID:1", "1/2"),
        ("OMIM:2", "Tumor predisposition syndrome 2", "HP:0100006", "PMID:2", "HP:0040281"),
        ("OMIM:3", "Tall syndrome", "HP:0000098", "PMID:3", "HP:0040281"),
        ("OMIM:4", "Seizure disorder", "HP:0001250", "PMID:4", "HP:0040281")]
GENES = "ncbi_gene_id\tgene_symbol\tassociation_type\tdisease_id\tsource\nx\tTP53\tMENDELIAN\tOMIM:1\tx\nx\tFOO\tMENDELIAN\tOMIM:2\tx\n"


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        d = Path(tempfile.mkdtemp())
        (d / "hp.obo").write_text(OBO)
        (d / "phenotype.hpoa").write_text(HEAD + "".join(f"{a}\t{b}\t\t{c}\t{r}\tPCS\t\t{f}\t\t\tP\tx\n" for a, b, c, r, f in ROWS)
                                          + "OMIM:1\tTumor predisposition syndrome 1\t\tHP:0000006\tPMID:1\tPCS\t\t\t\t\tI\tx\n")
        (d / "genes.txt").write_text(GENES)
        cls.ont = Ontology(d / "hp.obo")
        cls.r = LRRanker(cls.ont, AnnotationDB(d / "phenotype.hpoa", cls.ont, d / "genes.txt"))

    def test_kb(self):
        self.assertEqual(self.ont.resolve("HP:0099999"), "HP:0000098")
        self.assertEqual(self.ont.lookup("cns tumour"), "HP:0100006")
        self.assertAlmostEqual(parse_frequency("1/2"), 2 / 4)
        self.assertEqual(self.r.db.disease_genes["OMIM:1"], {"TP53"})

    def test_ranking_and_leakage(self):
        c = Case("c", ["HP:0100006", "HP:0001250"], papers=["PMID:1"])
        self.assertEqual(self.r.score(c).rank_of(["OMIM:1"]), 1)
        self.assertGreater(self.r.score(c, c.leak).rank_of(["OMIM:1"]), 1)
        with self.r.settings(gene_lr=100.0):
            self.assertEqual(self.r.score(Case("g", ["HP:0100006"], genes=["FOO"])).rank_of(["OMIM:2"]), 1)
        self.assertEqual(self.r.gene_lr, 0.0)
        self.assertEqual(gold_rank(np.array([1.0, 1.0, 0.0]), np.array([False, True, False])), 2)

    def test_cps(self):
        cps = CPS(self.r)
        self.assertEqual(cps.diseases, {"OMIM:1", "OMIM:2"})
        c = Case("c", ["HP:0100006"], ["HP:0001250"])
        self.assertEqual(cps.tumours(c), ["HP:0100006"])
        self.assertAlmostEqual(cps.share(self.r.score(c).probs), float(self.r.score(c).probs[:2].sum()))
        self.assertEqual(cps.panel(["OMIM:1", "OMIM:3"], families=False), ["TP53"])
        self.assertEqual(cps.panel(["OMIM:1", "OMIM:3"]), ["FOO", "TP53"])
        self.assertTrue(cps.spectrum("OMIM:1", c)[0]["present"])

    def test_family(self):
        self.assertEqual(family("Fanconi anemia, complementation group D1"), "fanconi anemia")
        self.assertEqual(family("Tuberous sclerosis-1"), family("Tuberous sclerosis-2"))
        self.assertEqual(family("Multiple endocrine neoplasia, type IIB"), "multiple endocrine neoplasia")
        self.assertEqual(family("Werner syndrome"), "werner syndrome")

    def test_family_history(self):
        from onco.family import DOMINANT, RECESSIVE, kinship, relatives
        self.assertEqual(self.r.db.inherit["OMIM:1"], {"HP:0000006"})
        self.assertEqual([kinship({DOMINANT}, d) for d in (1, 2, 3, None)], [0.5, 0.25, 0.125, 0.25])
        self.assertEqual((kinship({RECESSIVE}, 1, True), kinship({RECESSIVE}, 1), kinship(set(), 1)), (0.25, 0.0, 0.25))
        self.assertEqual(relatives("mother: CNS tumour at 31; aunt: osteosarcoma", self.ont)[0],
                         {"relative": "mother", "degree": 1, "sibling": False, "terms": ["HP:0100006"], "age": 31.0})
        self.assertEqual(relatives([{"relative": "brother", "cancer": "breast cancer", "age": "40"}])[0]["terms"], ["HP:0003002"])
        c = Case("c", ["HP:0001250"], papers=["PMID:1"], meta={"relatives": relatives("mother: CNS tumour", self.ont)})
        base = self.r.score(c).log_scores
        with self.r.settings(use_family=True):
            on = self.r.score(c).log_scores
            for d in self.r.diseases:
                self.assertAlmostEqual(on[self.r.d_index[d]] - base[self.r.d_index[d]], self.r.family_lr(c, d), places=6)
            self.assertGreater(on[0] - base[0], on[1] - base[1])
            leak = self.r.score(c, c.leak).log_scores[0]
            self.assertAlmostEqual(leak, sum(x["log_lr"] for x in self.r.contributions(c, "OMIM:1", c.leak))
                                   + self.r.family_lr(c, "OMIM:1", c.leak))
        np.testing.assert_allclose(self.r.score(c).log_scores, base)

    def test_family_rules(self):
        from types import SimpleNamespace
        from onco.family import rules
        par = {"HP:0003003": {"HP:0100273"}}
        ont = SimpleNamespace(ancestors=lambda t: frozenset({t} | par.get(t, set())))
        rel = lambda d, t, a: {"degree": d, "terms": [t], "age": a}
        names = lambda *a, **k: [x["rule"] for x in rules(ont, *a, **k)]
        self.assertEqual(names(["HP:0003003"], [rel(1, "HP:0003003", 45), rel(2, "HP:0012114", 60)], 55), ["Amsterdam II-style (Lynch)"])
        self.assertEqual(names([], [rel(3, "HP:0025318", 70)]), ["NCCN-style (hereditary breast and ovarian cancer)"])
        self.assertEqual(names([], [rel(2, "HP:0003002", 45)]), [])
        self.assertEqual(names(["HP:0002669"], [rel(1, "HP:0030448", 50)], 20), ["Chompret (Li-Fraumeni)"])
        self.assertEqual(names(["HP:0002669"], [rel(None, "HP:0030448", 50)], 20), [])
        self.assertEqual(rules(ont, ["HP:0006744"], [])[0]["genes"], ["TP53"])
        # two terms for one tumour (a subtype and its parent in the spectrum) are one tumour, two kinds are two
        par.update({"HP:0006779": {"HP:0002859", "HP:0012034"}, "HP:0002859": {"HP:0012034"}})
        self.assertEqual(names(["HP:0006779", "HP:0002859"], [], 20), [])
        self.assertEqual(names(["HP:0002859", "HP:0002669"], [], 20), ["Chompret (Li-Fraumeni)"])

    def test_tumour_markers(self):
        from onco.markers import read, table, targets
        got = lambda t: [(m["marker"].split()[0], m["context"], m["p"]) for m in read(t)]
        self.assertEqual(got("A colon adenocarcinoma. Loss of MLH1 and PMS2 expression."), [("mismatch", "colorectal", 0.2)])
        self.assertEqual(got("Rectal cancer. Loss of MSH2 and MSH6 expression."), [("mismatch", "methylation_excluded", 0.5)])
        self.assertEqual(got("Colon cancer, MSI-H. MLH1 promoter hypermethylation was detected."), [])
        self.assertEqual(got("A carotid paraganglioma. SDHB staining was negative."), [("SDHB", "paraganglioma", 0.8)])
        self.assertEqual(got("An atypical teratoid/rhabdoid tumour. Tumor cells showed a loss of INI1 expression."),
                         [("SMARCB1", "rhabdoid", 0.3)])
        for t in ("SMARCA4-deficient thoracic sarcoma. Complete loss of BRG1 was observed in the tumor nuclei.",
                  "There was no loss of mismatch repair (MMR) and no evidence of microsatellite instability-high (MSI-H).",
                  "Germline testing showed a pathogenic SMARCB1 variant with loss of INI1.",
                  "The DICER1 protein immunostaining was extensively positive in the tumor cells."):
            self.assertEqual(got(t), [], t)
        self.assertTrue(all(r["basis"] and r["source"] and 0 <= r["p"] <= 1 for rs in table().values() for r in rs))
        self.assertEqual(targets({"OMIM:9": "Lynch syndrome 1", "OMIM:8": "Paragangliomas 1"}, ["Lynch"]), {"OMIM:9"})
        c = Case("m", ["HP:0100006"], meta={"markers": [{"families": ["Lynch"], "p": 0.5}]})
        with self.r.settings(use_markers=True, _targets={("Lynch",): {"OMIM:2"}}):
            diff = self.r.score(c).log_scores - self.r.score(Case("m", ["HP:0100006"])).log_scores
        self.assertAlmostEqual(diff[1], math.log(0.5 * 100 + 0.5))
        self.assertEqual(int((abs(diff) > 1e-9).sum()), 1)

    def test_syndrome_families(self):
        cps = CPS(self.r)
        cps.family_of["OMIM:2"] = cps.family_of["OMIM:1"]
        self.assertEqual(cps.grouped(["OMIM:3", "OMIM:2", "OMIM:1"]), [{"family": cps.family_of["OMIM:1"], "members": ["OMIM:2", "OMIM:1"]}])
        self.assertEqual(cps.family_rank(["OMIM:3", "OMIM:2", "OMIM:1"], ["OMIM:1"]), 1)
        self.assertIsNone(cps.family_rank(["OMIM:3"], ["OMIM:3"]))

    def test_web_inputs(self):
        from onco import ui
        self.assertEqual(ui.family_rows("mother: breast cancer at 31; aunt: sarcoma"),
                         [{"relative": "mother", "cancer": "breast cancer at 31", "age": None},
                          {"relative": "aunt", "cancer": "sarcoma", "age": None}])
        prof = ui.profile(" 3 years", "female", ["CNS tumour"], [], [], [{"relative": "mother", "cancer": "osteosarcoma",
                          "age": float("nan")}, {"relative": "", "cancer": "", "age": None}], "")
        self.assertEqual(prof, {"id": "web-patient", "age": "3 years", "sex": "female", "present": ["CNS tumour"],
                                "family_history": [{"relative": "mother", "cancer": "osteosarcoma", "age": None}]})
        c = ui.case(prof, self.ont)
        self.assertEqual((c.present, c.meta["relatives"][0]["degree"]), (["HP:0100006"], 1))
        self.assertIn("Neoplasm of the central nervous system", ui.phenotype_names(self.ont))
        self.assertNotIn("All", ui.phenotype_names(self.ont))

    def test_calibrated(self):
        from onco.engine import calibrated
        p = calibrated(np.arange(30.0), (1.0, 0.6), 20)
        self.assertAlmostEqual(p.sum(), 1.0)
        self.assertAlmostEqual(p[10:].sum(), 0.6)
        self.assertEqual(int(np.argmax(p)), 29)

    def test_inputs(self):
        pp = {"id": "PMID_7_P1", "phenotypicFeatures": [{"type": {"id": "HP:0100006"}}, {"type": {"id": "HP:0001250"}, "excluded": True}],
              "interpretations": [{"diagnosis": {"disease": {"id": "OMIM:1"}, "genomicInterpretations": [
                  {"variantInterpretation": {"variationDescriptor": {"geneContext": {"symbol": "TP53"}}}}]}}]}
        c = from_phenopacket(pp)
        self.assertEqual((c.present, c.absent, c.truth, c.genes, c.papers), (["HP:0100006"], ["HP:0001250"], ["OMIM:1"], ["TP53"], ["PMID:7"]))
        p = from_profile({"present": ["CNS tumour"], "absent": ["HP:0001250"], "family_history": "sister: sarcoma"}, self.ont)
        self.assertEqual((p.present, p.absent, p.meta["family_history"]), (["HP:0100006"], ["HP:0001250"], "sister: sarcoma"))
        with self.assertRaises(SystemExit):
            from_profile({"present": ["not a term"]}, self.ont)


    def test_image_findings_count_at_their_reliability(self):
        # an image finding (reliability 0.2) moves the ranking less than the same finding from the note; p = 0 is
        # no information at all; the explanation says it came from an image
        note, img = Case("n", ["HP:0001250"]), Case("i", ["HP:0001250"], meta={"reliability": {"HP:0001250": 0.2}})
        none = Case("z", ["HP:0001250"], meta={"reliability": {"HP:0001250": 0.0}})
        d = self.r.d_index["OMIM:4"]
        full, part, zero = (self.r.score(x).log_scores[d] for x in (note, img, none))
        self.assertGreater(full, part)
        self.assertGreater(part, zero)
        self.assertAlmostEqual(zero, 0.0)
        self.assertIn("image finding, counted at 20%", " ".join(self.r.evidence(img, "OMIM:4")))
        from onco.engine import trusted
        self.assertEqual(trusted(img).present, [])
        self.assertEqual(trusted(note).present, ["HP:0001250"])

    def test_negative_gene_lowers_not_rules_out(self):
        c = Case("c", ["HP:0100006"])
        neg = Case("n", ["HP:0100006"], meta={"genes_negative": ["TP53"]})
        both = Case("b", ["HP:0100006"], genes=["TP53"], meta={"genes_negative": ["TP53"]})
        d = self.r.d_index["OMIM:1"]
        self.assertAlmostEqual(self.r.score(c).log_scores[d] - self.r.score(neg).log_scores[d], math.log(10))
        self.assertAlmostEqual(self.r.score(both).log_scores[d], self.r.score(c).log_scores[d])   # causal variant wins


class StubOnt:
    # a small ontology for rule tests: term -> parents
    def __init__(self, parents, names=None):
        self.parents, self.names = parents, names or {}

    def ancestors(self, t):
        out, stack = {t}, [t]
        while stack:
            for p in self.parents.get(stack.pop(), ()):
                if p not in out:
                    out.add(p)
                    stack.append(p)
        return frozenset(out)

    def name(self, t):
        return self.names.get(t, t)


CANCERS = StubOnt({"HP:0003003": ["HP:0030731"], "HP:0003002": ["HP:0030731"], "HP:0025318": ["HP:0030731"],
                   "HP:0012114": ["HP:0030731"], "HP:0030731": ["HP:0002664"], "HP:0002669": ["HP:0100242"],
                   "HP:0100242": ["HP:0002664"], "HP:0002893": ["HP:0002664"], "HP:0008200": ["HP:0000118"],
                   "HP:0030405": ["HP:0002664"], "HP:0006744": ["HP:0030731"], "HP:0001249": ["HP:0000118"]})


class TestPredisposition(unittest.TestCase):
    def test_relatives_from_text(self):
        from onco.predisposition import relatives_from_text
        t = ("Her mother had breast cancer at age 42 and her maternal aunt was diagnosed with ovarian cancer at 55. "
             "His father's brother died of colon cancer in his 40s. Her sister and her brother had sarcoma. "
             "There was no family history of cancer in her cousins. The patient's son is healthy.")
        got = [(x["relative"], x["degree"], x["side"], x["sex"], x["terms"], x["age"]) for x in relatives_from_text(t)]
        self.assertEqual(got, [("mother", 1, "maternal", "female", ["HP:0003002"], 42.0),
                               ("maternal aunt", 2, "maternal", "female", ["HP:0025318"], 55.0),
                               ("father's brother", 2, "paternal", "male", ["HP:0003003"], 45.0),
                               ("sister", 1, "", "female", ["HP:0030448"], None),
                               ("brother", 1, "", "male", ["HP:0030448"], None)])

    def test_polyps_and_cues(self):
        from onco.predisposition import CONSANGUINITY, polyp_counts
        self.assertEqual(polyp_counts("more than 100 adenomatous polyps; 12 hamartomatous polyps"),
                         {"adenomas": 101, "hamartomatous": 12})
        self.assertEqual(polyp_counts("two tubular adenomas were removed"), {"adenomas": 2, "hamartomatous": 0})
        self.assertIsNone(CONSANGUINITY.search("born of non-consanguineous parents"))
        self.assertTrue(CONSANGUINITY.search("the parents are consanguineous"))

    def test_patient_rules(self):
        from onco.predisposition import patient_rules
        rules = lambda present, age, text="", rel=(): [x["rule"] for x in patient_rules(
            CANCERS, present, [t for t in present if "HP:0002664" in CANCERS.ancestors(t)], age, text, list(rel))]
        self.assertEqual(rules(["HP:0003003", "HP:0012114"], 52), [])
        self.assertEqual(rules(["HP:0003003", "HP:0012114"], 52, "a metachronous primary"), ["Two or more primary cancers"])
        self.assertEqual(rules(["HP:0003002", "HP:0025318"], 60), ["Breast and ovarian cancer in the same person"])
        self.assertIn("MEN1: two of parathyroid, pituitary and pancreatic tumours", rules(["HP:0002893", "HP:0008200"], 40))
        self.assertEqual(rules(["HP:0003003"], 30, "Colonoscopy showed hundreds of adenomatous polyps."),
                         ["10 or more colorectal adenomas"])
        kids = rules(["HP:0006744", "HP:0001249"], 3, "", [{"relative": "mother", "degree": 1, "side": "maternal", "age": 30},
                                                         {"relative": "maternal aunt", "degree": 2, "side": "maternal", "age": 40}])
        self.assertEqual(kids, ["Childhood: tumour type that suggests a predisposition",
                                "Childhood: features of a predisposition syndrome", "Childhood: relatives with cancer before 45"])

    def test_diagnostic_criteria(self):
        from onco.predisposition import diagnostic
        ont = StubOnt({"HP:0009732": ["HP:0001067"], "HP:0033714": ["HP:0002858"], "HP:0009588": ["HP:0100008"]})
        rules = lambda present: [x["rule"].split(":")[0] for x in diagnostic(ont, present)]
        self.assertEqual(rules(["HP:0007565", "HP:0009732"]), ["NF1"])          # cafe-au-lait spots and a plexiform neurofibroma
        self.assertEqual(rules(["HP:0007565"]), [])
        self.assertEqual(rules(["HP:0009719", "HP:0009729"]), ["Tuberous sclerosis"])           # two major
        self.assertEqual(rules(["HP:0009719", "HP:0009722", "HP:0005562"]), ["Tuberous sclerosis"])   # one major, two minor
        self.assertEqual(rules(["HP:0009722", "HP:0005562", "HP:0007449"]), [])                 # minor features alone
        self.assertEqual(rules(["HP:0009588", "HP:0033714"]), ["NF2-related schwannomatosis"])
        self.assertEqual(rules(["HP:0033714", "HP:0002888"]), [])          # several meningiomas do not count again as a minor
        self.assertEqual(rules(["HP:0005948", "HP:0005584"]), ["Birt-Hogg-Dube"])
        self.assertEqual(rules(["HP:0005584"]), [])
        self.assertEqual(rules(["HP:0007437"]), ["HLRCC"])
        self.assertEqual(rules(["HP:0000131", "HP:0006766"]), ["HLRCC"])

    def test_diagnostic_from_text(self):
        from onco.predisposition import diagnostic
        ont = StubOnt({})
        rules = lambda present, text="", age=None: [x["rule"].split(":")[0] for x in diagnostic(ont, present, text, age)]
        self.assertEqual(rules(["HP:0000957"], "numerous cafe-au-lait spots and freckling in the axillae"), ["NF1"])
        self.assertEqual(rules(["HP:0000957"], "one cafe-au-lait spot and freckles on the face"), [])
        gorlin = ["HP:0010603", "HP:0010610", "HP:0000316"]          # keratocyst, palmar pits, hypertelorism
        self.assertEqual(rules(gorlin, "", 12), ["Gorlin"])
        self.assertEqual(rules(gorlin, "", 40), [])                      # one keratocyst after 20 is not a major feature
        self.assertEqual(rules(gorlin, "a jaw cyst was removed at the age of 9", 40), ["Gorlin"])

    def test_more_syndrome_criteria(self):
        from onco.predisposition import diagnostic
        ont = StubOnt({"HP:0002066": ["HP:0001251"], "HP:0007565": ["HP:0000957"], "HP:0000957": ["HP:0000953"],
                       "HP:0000953": ["HP:0001000"], "HP:0008404": ["HP:0001597"]})
        rules = lambda present, text="": [x["rule"].split(":")[0] for x in diagnostic(ont, present, text)]
        self.assertEqual(rules(["HP:0011672", "HP:0030428"]), ["Carney complex"])        # cardiac and skin myxomas
        self.assertEqual(rules(["HP:0011672"], "spotty pigmentation of the lips"), ["Carney complex"])
        self.assertEqual(rules(["HP:0011672"]), [])
        self.assertEqual(rules(["HP:0002066", "HP:0001009", "HP:0006254"]), ["Ataxia-telangiectasia"])
        self.assertEqual(rules(["HP:0002066", "HP:0001009"]), [])
        self.assertEqual(rules(["HP:0007588", "HP:0008404", "HP:0002745"]), ["Dyskeratosis congenita"])   # the triad
        self.assertEqual(rules(["HP:0002745", "HP:0001915", "HP:0009926", "HP:0002216"]), ["Dyskeratosis congenita"])
        self.assertEqual(rules(["HP:0002745", "HP:0001915", "HP:0009926"]), [])
        self.assertEqual(rules(["HP:0007565", "HP:0008404", "HP:0002745"]), [])          # cafe-au-lait spots are not DC pigmentation

    def test_hdgc_and_jps(self):
        from onco.predisposition import hdgc, jps
        ont = StubOnt({"HP:0033770": ["HP:0012126"], "HP:0100336": ["HP:0000202"]})
        dgc = "Biopsy of the gastric mass showed signet ring cell carcinoma."
        self.assertTrue(hdgc(ont, ["HP:0033770"], ["HP:0033770"], 34, dgc, []))
        self.assertFalse(hdgc(ont, ["HP:0033770"], ["HP:0033770"], 62, dgc, []))
        self.assertTrue(hdgc(ont, ["HP:0033770"], ["HP:0033770"], 62, dgc, [{"degree": 1, "terms": ["HP:0100336"]}]))
        self.assertTrue(hdgc(ont, ["HP:0033770"], ["HP:0033770"], 62, dgc, [{"degree": 1, "terms": ["HP:0033770"]}]))
        self.assertFalse(hdgc(ont, [], [], 39, "Endoscopy showed diffuse-type nodular gastritis of the stomach.", []))
        self.assertEqual(jps("Colonoscopy showed dozens of polyps. Histology was consistent with juvenile polyps.", [])[0]["rule"],
                         "Juvenile polyposis: WHO criteria")
        self.assertEqual(jps("Numerous polyps were removed; they were hamartomatous polyps.", [])[0]["rule"],
                         "Multiple hamartomatous or juvenile polyps")
        self.assertEqual(jps("A single juvenile polyp was removed.", []), [])
        self.assertEqual(jps("One juvenile polyp was removed. Her brother also had colon polyps.", [])[0]["reason"],
                         "juvenile polyps and a relative with polyps")

    def test_premm5(self):
        from onco.predisposition import premm5
        father = [{"relative": "father", "degree": 1, "terms": ["HP:0003003"], "age": 50}]
        x = premm5(CANCERS, ["HP:0003003"], 45, "male", "", father)
        self.assertAlmostEqual(x["probability"], 0.148, places=3)
        self.assertTrue(x["test"])
        self.assertAlmostEqual(premm5(CANCERS, ["HP:0003003"], 70, "female", "", [])["probability"], 0.013, places=3)
        self.assertFalse(premm5(CANCERS, [], 22, "male", "", [])["test"])      # over 2.5% but no Lynch-spectrum cancer
        self.assertIsNone(premm5(CANCERS, ["HP:0003003"], None, "male", "", []))

    def test_age_lr(self):
        from onco.predisposition import age_lr, tumour_log_lr
        self.assertAlmostEqual(age_lr(CANCERS, "MLH1", "HP:0003003", 35, "male"), 11.56, places=2)
        self.assertAlmostEqual(age_lr(CANCERS, "TP53", "HP:0003002", 28, "female"), 3.73, places=2)    # conditional row
        self.assertIsNone(age_lr(CANCERS, "MLH1", "HP:0003003", None, "male"))
        self.assertIsNone(age_lr(CANCERS, "BRCA2", "HP:0003003", 50, "male"))                     # no row: no evidence
        self.assertAlmostEqual(tumour_log_lr(CANCERS, "MLH1", ["HP:0003003", "HP:0003003"], 35, "male"),
                               math.log(age_lr(CANCERS, "MLH1", "HP:0003003", 35, "male")))

    def test_pedigree(self):
        from onco.predisposition import carrier_chance, pedigree_log_lr
        mother = {"relative": "mother", "degree": 1, "side": "maternal", "terms": ["HP:0003003"], "age": 40, "sex": "female"}
        uncle = {"relative": "paternal uncle", "degree": 2, "side": "paternal", "terms": ["HP:0003003"], "age": 40, "sex": "male"}
        self.assertEqual([carrier_chance(mother, "maternal"), carrier_chance(mother, "paternal"), carrier_chance(uncle, "paternal"),
                          carrier_chance({"relative": "sister", "degree": 1}, "paternal"),
                          carrier_chance({"relative": "cousin", "degree": 3, "side": "maternal"}, "maternal")], [1.0, 0.0, 0.5, 0.5, 0.25])
        one_side = pedigree_log_lr(CANCERS, "MLH1", [mother, dict(mother, relative="maternal aunt", degree=2)])
        both_sides = pedigree_log_lr(CANCERS, "MLH1", [mother, dict(uncle, relative="paternal aunt", sex="female")])
        self.assertGreater(one_side, both_sides)            # cancers on one side fit one inherited variant better
        self.assertEqual(pedigree_log_lr(CANCERS, "MLH1", []), 0.0)

    def test_expected_yield(self):
        from onco.predisposition import expected_yield
        base = expected_yield(CANCERS, ["HP:0030405"], 60, "male", [])
        self.assertAlmostEqual(base["yield"], 0.133, places=3)                 # no tabled gene: the unselected yield
        lynch = expected_yield(CANCERS, ["HP:0003003"], 35, "male", [
            {"relative": "mother", "degree": 1, "side": "maternal", "terms": ["HP:0003003"], "age": 40, "sex": "female"}])
        self.assertGreater(lynch["yield"], base["yield"])
        self.assertGreater(lynch["by_gene"]["MLH1"], lynch["by_gene"]["BRCA1"])
        self.assertAlmostEqual(expected_yield(CANCERS, ["HP:0006744"], 3, "", [])["yield"], 27 / 39)


class TestNotesReport(unittest.TestCase):
    def test_ablation(self):
        import pandas as pd
        from onco.notes import ablation, paper_of
        self.assertEqual([paper_of("pmcp:8021328-1"), paper_of("mc:PMC123_01")], ["pmcp:8021328", "mc:PMC123"])
        row = lambda case, group, label, tier, refer, rules="", t=False: {
            "case": case, "group": group, "label": label, "tier": tier, "refer": refer, "share_flag": True,
            "tumour_rules": t, "markers": False, "family_rules": False, "patient_rules": bool(rules), "rule_names": rules}
        df = pd.DataFrame([row("a-1", "syndrome", "NF1", "criteria", True, "NF1: two or more NIH features"),
                           row("b-1", "syndrome", "Lynch", "criteria", True, "PREMM5 2.5% or more (Lynch)"),
                           row("c-1", "syndrome", "VHL", "criteria", True, t=True),
                           row("d-1", "syndrome", "VHL", "pattern", True),
                           row("e-1", "other tumour", "", "low", False), row("f-1", "other tumour", "", "criteria", True, t=True)])
        sens = [r[1].split(" ")[0] for r in ablation(df)]
        self.assertEqual(sens, ["25.0", "25.0", "25.0", "25.0", "50.0", "75.0", "100.0", "100.0"])
        self.assertEqual([r[3].split(" ")[0] for r in ablation(df)][-2:], ["50.0", "0.0"])

    def test_fresh_sets(self):
        import json
        import tempfile
        from pathlib import Path
        from onco.notes import fresh_files, records, run
        self.assertEqual(fresh_files("fresh2"), ("pmc_fresh2.jsonl", "multicare_fresh2.jsonl"))
        with tempfile.TemporaryDirectory() as d:
            Path(d, "pmc_fresh2.jsonl").write_text(json.dumps({"id": "n1", "paper": "1", "source": "pmc", "label": ""}) + "\n")
            self.assertEqual([x["id"] for x in records(d, "fresh2")], ["n1"])
            self.assertEqual(list(records(d, "fresh3")), [])
            Path(d, "notes_fresh2_started.json").write_text(json.dumps({"runs": []}))
            with self.assertRaises(SystemExit):
                run(None, d, "fresh2", out=d)          # a fresh set runs once

    def test_llm_referral_parsing(self):
        import importlib.util
        from pathlib import Path
        spec = importlib.util.spec_from_file_location("llm_ref", Path(__file__).parent / "scripts" / "llm_referral_onco.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        self.assertEqual(m.without_masked("A boy with [masked] syndrome. He had a fever. His [masked] test was positive."),
                         ("He had a fever.", 2))
        x = m.parse('Sure: {"refer": "yes", "probability": 1.7, "reason": "young age"}')
        self.assertEqual((x["llm_refer"], x["llm_probability"], x["parsed"]), (True, 1.0, True))
        self.assertFalse(m.parse("no json here")["parsed"])


class TestByDisease(unittest.TestCase):
    def test_ranker_against_combined(self):
        from types import SimpleNamespace as NS
        import pandas as pd
        from onco.evaluate import by_disease
        e = NS(r=NS(db=NS(names={"A": "Disease A", "B": "Disease B", "X": "Lookalike"})), cps=NS(diseases={"A", "B"}))
        x = pd.DataFrame({"truth": ["A"] * 3 + ["B"], "ranker": [1, 1, 1, 2], "combined": [2, 2, 2, 1],
                          "combined first": ["X"] * 3 + ["B"], "findings": ["t1|t2"] * 3 + ["t3"]})
        rows, summary = by_disease(x, e)
        self.assertEqual(rows[0], ["Disease A", 3, 1, "100", "0", "Lookalike (not a CPS)"])
        self.assertEqual(summary, {"each disease once": [50.0, 50.0], "without Disease A (3 patients)": [0.0, 100.0]})


class TestNumbers(unittest.TestCase):
    def test_numbers_from_results(self):
        import json
        import tempfile
        from pathlib import Path
        import pandas as pd
        from onco.numbers import cap, collect, fill, tables
        self.assertEqual(cap("fresh2"), "FreshTwo")
        with tempfile.TemporaryDirectory() as d:
            row = lambda case, group, label, tier, refer: {
                "case": case, "group": group, "label": label, "tier": tier, "refer": refer, "share_flag": True, "share": 0.5,
                "yield": 0.1, "premm5": float("nan"), "rank": 1, "family_rank": 1, "rank_without_evidence": 2,
                "family_rank_without_evidence": 2, "tumour_rules": False, "markers": False, "family_rules": tier == "criteria"}
            pd.DataFrame([row("a-1", "syndrome", "NF1", "criteria", True), row("b-1", "syndrome", "Lynch", "low", False),
                          row("c-1", "other tumour", "", "low", False), row("d-1", "other tumour", "", "pattern", True)]
                         ).to_csv(Path(d, "notes_fresh2_cases.csv"), index=False)
            Path(d, "evaluation.json").write_text(json.dumps({
                "held referral": {"referral, tier 1 (a criterion): sensitivity, CPS patients": "38.5 (8.3 to 65.8)"},
                "control": {"patients": 500, "referred": 1}}))
            N = collect(d)
            self.assertEqual((N["notesFreshTwoTierOneSens"], N["notesFreshTwoTierBothSpec"], N["notesFreshTwoPublishedSens"]),
                             ("50.0", "50.0", "50.0"))
            self.assertEqual((N["ppHeldTierOneSens"], N["ppHeldTierOneSensCI"], N["ppControlPct"]), ("38.5", "8.3 to 65.8", "0.2"))
            readme = Path(d, "README.md")
            readme.write_text("a\n<!-- numbers:onetime -->\n<!-- /numbers -->\nb\n<!-- numbers:none -->\nold\n<!-- /numbers -->\nc\n")
            self.assertEqual(fill(readme, tables(N)), 1)
            self.assertEqual(fill(readme, tables(N)), 1)
            text = readme.read_text(encoding="utf-8")
            self.assertIn("| tier 1 (refer): sensitivity / specificity % | 50.0 / 100.0 |", text)
            self.assertTrue(text.endswith("b\n<!-- numbers:none -->\nold\n<!-- /numbers -->\nc\n"))


class TestImagesAndFollowup(unittest.TestCase):
    def test_section_prompts(self):
        from onco import images as im
        items = [{"id": "HP:0002666", "name": "Pheochromocytoma"}, {"id": "HP:0000107", "name": "Renal cyst"}]
        imgs = [{"path": "a.png", "modality": "CT", "when": "current", "date": "2026-11-01"},
                {"path": "b.png", "modality": "CT", "when": "prior", "date": "2025-10-01"}]
        system, user = im.prompt("scan", imgs, 30, "female", "Pheochromocytoma at 30.", items)
        self.assertIn("radiologist", system)
        self.assertIn("never name a disease", system)
        self.assertIn("RECIST 1.1", user)
        self.assertIn("2025-10-01", user)
        self.assertIn('"checklist": {"1": "present|absent|cannot assess", "2"', user)
        self.assertIn("bilateral", user)
        _, one = im.prompt("scan", imgs[:1], 30, "female", "", [])
        self.assertNotIn("RECIST", one)          # no prior: no comparison
        self.assertNotIn("checklist", one)
        for k in im.SECTIONS:
            system, user = im.prompt(k, imgs[:1], None, None, "", items)
            self.assertIn(im.SECTIONS[k]["role"], system)
            self.assertIn("Rules:", user)
        _, path = im.prompt("pathology", imgs[:1], None, None, "", [])
        self.assertIn("internal control", path)

    def test_parse_reply(self):
        from onco import images as im
        items = [{"id": "HP:0002666", "name": "Pheochromocytoma"}, {"id": "HP:0000107", "name": "Renal cyst"},
                 {"id": "HP:0001250", "name": "Seizure"}]
        raw = ('Thinking... {"draft": 1} ' + json.dumps({
            "findings": [{"finding": "Mass in the left adrenal gland", "location": "left adrenal", "size": "3 cm",
                          "confidence": "probable", "change": "new"},
                         {"finding": "Hepatic lesion", "confidence": "possible", "change": "resolved"}],
            "pertinent_negatives": ["No renal cyst", "Liver normal"],
            "checklist": {"1": "present", "2": "absent", "3": "cannot assess", "9": "present"},
            "changes": [{"lesion": "left adrenal mass", "change": "new", "details": "not on the prior"}]}))
        res = im.parse("scan", raw, items)
        self.assertTrue(res.parsed)
        self.assertIn("Mass in the left adrenal gland (left adrenal), 3 cm [new]", res.text)
        self.assertNotIn("Hepatic lesion", res.text)               # resolved: not in the current study
        self.assertIn("No renal cyst.", res.text)
        self.assertNotIn("Liver normal", res.text)                 # names no finding to mark absent
        self.assertEqual(res.checklist, {"HP:0002666": "present", "HP:0000107": "absent", "HP:0001250": "cannot assess"})
        self.assertEqual(res.changes[0]["change"], "new")
        self.assertFalse(im.parse("scan", "no json here").parsed)

        class F:
            def __init__(self, t, st, ev): self.hpo_id, self.status, self.evidence = t, st, ev
        present, absent, quotes = im.findings(res, lambda text: [F("HP:0100006", "present", "Mass in the left adrenal")])
        self.assertEqual(present, ["HP:0100006", "HP:0002666"])
        self.assertEqual(absent, ["HP:0000107"])
        self.assertIn("checklist", quotes["HP:0002666|present"])

    def test_checklist_from_leading_diseases(self):
        from onco import images as im
        d = Path(tempfile.mkdtemp())
        obo = OBO + "".join(f"\n[Term]\nid: {i}\nname: {n}\nis_a: {p}\n" for i, n, p in [
            ("HP:0001574", "Abnormality of the integument", "HP:0000118"),
            ("HP:0000957", "Cafe-au-lait spot", "HP:0001574"),
            ("HP:0001480", "Freckling", "HP:0001574"),
            ("HP:0002666", "Pheochromocytoma", "HP:0002664"),
            ("HP:0034880", "Adrenal mass", "HP:0002664")])
        (d / "hp.obo").write_text(obo)
        rows = [("OMIM:9", "Neurofibromatosis", "HP:0000957", "HP:0040281"), ("OMIM:9", "Neurofibromatosis", "HP:0001480", "1/2"),
                ("OMIM:8", "Paraganglioma", "HP:0002666", "HP:0040281"), ("OMIM:8", "Paraganglioma", "HP:0034880", "1/2")]
        (d / "a.hpoa").write_text(HEAD + "".join(f"{a}\t{b}\t\t{c}\tPMID:9\tPCS\t\t{f}\t\t\tP\tx\n" for a, b, c, f in rows))
        (d / "g.txt").write_text(GENES)
        ont = Ontology(d / "hp.obo")
        r = LRRanker(ont, AnnotationDB(d / "a.hpoa", ont, d / "g.txt"))
        skin = [x["name"] for x in im.checklist(r, "skin", ["OMIM:9", "OMIM:8"])]
        self.assertEqual(skin, ["Cafe-au-lait spot", "Freckling"])
        scan = [x["name"] for x in im.checklist(r, "scan", ["OMIM:8", "OMIM:9"])]
        self.assertEqual(scan, ["Adrenal mass"])                     # a scan shows a place, not a histological type
        self.assertIn("Pheochromocytoma", [x["name"] for x in im.checklist(r, "pathology", ["OMIM:8"])])
        self.assertEqual(im.checklist(r, "skin", ["OMIM:9"], known=["HP:0000957"])[0]["name"], "Freckling")

    def test_checklist_asks_what_each_image_can_show(self):
        # scans ask for the place a tumour type makes a mass in, skin photographs leave out brain tumours HPO files
        # under skin, and a pathology slide of one tissue is not asked about tumours elsewhere
        from onco import images as im
        d = Path(tempfile.mkdtemp())
        obo = OBO + "".join(f"\n[Term]\nid: {i}\nname: {n}\n" + "".join(f"is_a: {p}\n" for p in ps) for i, n, ps in [
            ("HP:0011793", "Neoplasm by anatomical site", ["HP:0002664"]),
            ("HP:0011792", "Neoplasm by histology", ["HP:0002664"]),
            ("HP:0009726", "Renal neoplasm", ["HP:0011793"]),
            ("HP:0005584", "Renal cell carcinoma", ["HP:0009726"]),
            ("HP:0002669", "Osteosarcoma", ["HP:0011792"]),
            ("HP:0001574", "Abnormality of the integument", ["HP:0000118"]),
            ("HP:0008069", "Neoplasm of the skin", ["HP:0001574", "HP:0011793"]),
            ("HP:0200022", "Choroid plexus papilloma", ["HP:0008069"]),
            ("HP:0000957", "Cafe-au-lait spot", ["HP:0001574"]),
            ("HP:0011748", "Adrenocorticotropic hormone deficiency", ["HP:0000118"])])
        (d / "hp.obo").write_text(obo)
        rows = [("OMIM:7", "Syndrome", t, "HP:0040281") for t in
                ("HP:0005584", "HP:0002669", "HP:0200022", "HP:0000957", "HP:0011748")]
        (d / "a.hpoa").write_text(HEAD + "".join(f"{a}\t{b}\t\t{c}\tPMID:9\tPCS\t\t{f}\t\t\tP\tx\n" for a, b, c, f in rows))
        (d / "g.txt").write_text(GENES)
        ont = Ontology(d / "hp.obo")
        r = LRRanker(ont, AnnotationDB(d / "a.hpoa", ont, d / "g.txt"))
        names = lambda sec, **kw: [x["name"] for x in im.checklist(r, sec, ["OMIM:7"], **kw)]
        self.assertEqual(names("skin"), ["Cafe-au-lait spot"])
        self.assertIn("Renal neoplasm", names("scan"))
        self.assertNotIn("Renal cell carcinoma", names("scan"))
        self.assertNotIn("Adrenocorticotropic hormone deficiency", names("scan"))
        self.assertEqual(set(names("pathology")) & {"Renal cell carcinoma", "Osteosarcoma"},
                         {"Renal cell carcinoma", "Osteosarcoma"})
        self.assertIn("Renal cell carcinoma", names("pathology", region="Kidney biopsy"))
        self.assertNotIn("Osteosarcoma", names("pathology", region="Kidney biopsy"))
        self.assertIn("Osteosarcoma", names("pathology", region="not a known tissue"))   # unknown: ask everything

    def test_tumour_results_are_read(self):
        # every abnormal tumour result is written as a sentence the tumour result reader finds; normal ones are not
        from onco import followup as fu
        from onco.markers import read
        context = "Colon adenocarcinoma. Paraganglioma. Atypical teratoid/rhabdoid tumour. Small cell " \
                  "carcinoma of the ovary, hypercalcaemic type. Sertoli-Leydig cell tumour. "
        expect = {"mmr": "mismatch repair deficiency in the tumour", "sdhb": "SDHB loss in the tumour",
                  "smarcb1": "SMARCB1 (INI1) loss in the tumour", "smarca4": "SMARCA4 (BRG1) loss in the tumour",
                  "dicer1": "DICER1 hotspot variant in the tumour"}
        for test, (name, opts) in fu.TUMOUR_TESTS.items():
            for label, kind, sentence in opts:
                got = [m["marker"] for m in read(context + sentence)]
                if test in expect and kind == "abnormal":
                    self.assertIn(expect[test], got, sentence)
                elif test in expect:
                    self.assertEqual(got, [], sentence)
        mlh1 = fu.tumour_sentence("mmr", "Loss of MLH1 and PMS2")[1]
        sporadic = read(context + mlh1 + " " + fu.tumour_sentence("mlh1_methylation", "Methylated")[1])
        self.assertEqual(sporadic, [])                                 # methylated: sporadic, not a criterion
        unmeth = read(context + mlh1 + " " + fu.tumour_sentence("mlh1_methylation", "Not methylated")[1])
        self.assertEqual(unmeth[0]["context"], "methylation_excluded")

    def test_gene_results(self):
        from onco import followup as fu
        causal, negative, rows = fu.gene_effects([
            {"genes": ["msh2"], "result": "variant found", "classification": "pathogenic", "zygosity": "heterozygous"},
            {"genes": ["BRCA1"], "result": "variant found", "classification": "uncertain significance (VUS)"},
            {"genes": ["MLH1", "MSH2", "PMS2"], "result": "no variant found"}])
        self.assertEqual(causal, ["MSH2"])
        self.assertEqual(negative, ["MLH1", "PMS2"])                  # a causal variant beats a negative test
        self.assertIn("not used", rows[1]["effect"])
        self.assertIn("uninformative", rows[2]["effect"])

    def test_relative_named_twice_is_one_relative(self):
        from onco.predisposition import relatives_from_text as rel
        once = rel("Her mother had breast cancer at 45. Her mother's breast cancer was treated with surgery.")
        self.assertEqual([(x["relative"], x["age"]) for x in once], [("mother", 45.0)])
        aunt = rel("Her maternal aunt had ovarian cancer at 50. The aunt's ovarian cancer recurred.")
        self.assertEqual(len(aunt), 1)
        two = rel("Her sister had breast cancer at 40. Her sister had breast cancer at 45.")
        self.assertEqual(len(two), 2)               # different ages: two sisters
        sides = rel("Her maternal aunt had ovarian cancer at 50 and her paternal aunt had ovarian cancer at 60.")
        self.assertEqual(len(sides), 2)

    def test_conflicting_gene_results_are_flagged(self):
        from onco import followup as fu
        causal, negative, rows = fu.gene_effects([
            {"genes": ["RET"], "result": "variant found", "classification": "pathogenic"},
            {"genes": ["RET"], "result": "no variant found"}])
        self.assertEqual(causal, ["RET"])
        self.assertEqual(negative, [])
        self.assertTrue(all("Conflicts with another result for RET" in r["effect"] for r in rows))

    def test_no_tumour_test_after_a_causal_variant(self):
        from onco import followup as fu
        a = {"flag": {"tier": "criteria"}, "syndromes": [{"genes": ["SDHB"]}], "panel": ["SDHB"],
             "gene_rows": [{"genes": ["SDHB"], "classification": "pathogenic"}], "genes_negative": [],
             "followup_status": []}
        steps = fu.next_steps(a, {"note": "Paraganglioma of the neck at 30.", "gene_results": [{}]})
        self.assertNotIn("tumour", [x["kind"] for x in steps])

    def test_next_steps(self):
        from onco import followup as fu
        a = {"flag": {"tier": "criteria"}, "syndromes": [{"genes": ["MLH1", "MSH2"]}], "panel": ["MLH1", "MSH2", "APC"],
             "gene_rows": [], "genes_negative": [], "followup_status": []}
        spec = {"note": "Adenocarcinoma of the sigmoid colon at 41."}
        steps = fu.next_steps(a, spec)
        self.assertEqual([x["kind"] for x in steps], ["tumour", "germline"])
        self.assertTrue(steps[1]["test"].startswith("Germline multigene panel (MLH1, MSH2, APC"))
        self.assertIn("same time", steps[1]["why"])
        done = dict(spec, tumour_results=[{"test": "mmr", "label": "Loss of MLH1 and PMS2", "kind": "abnormal",
                                           "sentence": fu.tumour_sentence("mmr", "Loss of MLH1 and PMS2")[1]}])
        steps = fu.next_steps(a, done)
        self.assertEqual(steps[0]["key"], "mlh1_methylation")      # MLH1 loss: methylation first
        low = dict(a, flag={"tier": "low"})
        self.assertEqual(fu.next_steps(low, {"note": ""}), [])
        vus = dict(a, gene_rows=[{"genes": ["MSH2"], "classification": "uncertain significance (vus)"}])
        steps = fu.next_steps(vus, {"note": "", "gene_results": [{}]})
        self.assertEqual([x["test"] for x in steps], ["Do not act on the variant of uncertain significance"])
        pos = dict(a, gene_rows=[{"genes": ["MSH2"], "classification": "pathogenic"}])
        self.assertIn("relatives", fu.next_steps(pos, {"note": "", "gene_results": [{}]})[0]["test"])


@unittest.skipUnless((Path(__file__).parent / "data/kb/hp.obo").exists(), "needs data/kb")
class TestGroundingMixups(unittest.TestCase):
    """Label review, Dec 10: findings mixed up ('webbed neck' cited to 'Short neck', 'seizures' cited to 'Autism') and
    knowledge-only statements. Real HPO, hand-made evidence."""
    @classmethod
    def setUpClass(cls):
        from onco.engine import Engine
        from onco.part4 import Item
        cls.r = Engine(log=lambda *a: None).r
        cls.pack = {
            "P1": Item("P1", "patient", "Patient: 'Webbed neck' is present", "HP:0000465", "present"),
            "P2": Item("P2", "patient", "Patient: 'Short neck' is present", "HP:0000470", "present"),
            "P3": Item("P3", "patient", "Patient: 'Autism' is present", "HP:0000717", "present"),
            "K2": Item("K2", "knowledge", "Has 'Webbed neck'; Noonan syndrome 1 shows this in ~40% of cases. LR 5.00",
                       "HP:0000465", role="for", freq=.4, lr=5.0)}

    def test_unquoted_finding_no_item_is_about(self):
        from onco.part4 import unquoted_findings
        p = self.pack
        self.assertEqual(unquoted_findings("The patient has autism and seizures [P3].", [p["P3"]], self.r), ["seizures"])
        self.assertEqual(unquoted_findings("Webbed neck is present [P1].", [p["P1"]], self.r), [])
        # 'falls under' is how a broader term is named, not the finding 'Falls'
        self.assertEqual(unquoted_findings("Webbed neck is present, the broader term it falls under [P1].",
                                           [p["P1"]], self.r), [])

    def test_wrong_patient_item_is_pointed_at_the_right_one(self):
        from onco.part4 import check_trace
        s = "The patient has a webbed neck, which Noonan syndrome 1 shows in ~40% of cases [P2, K2]."
        case = type("C", (), {})()
        r = self.r
        orig = r.terms
        r.terms = lambda c, absent=False: [] if absent else ["HP:0000465", "HP:0000470", "HP:0000717"]
        try:
            kept, removed = check_trace({"supports": [s]}, self.pack, r, case, ["Noonan syndrome 1"])
        finally:
            r.terms = orig
        self.assertFalse(removed, removed)
        self.assertIn("[P1, K2]", kept["supports"][0]["text"])
        self.assertIn("citation P2 -> P1", kept["supports"][0]["repaired"][0])

    def test_knowledge_only_statement_gets_the_patient_finding(self):
        from onco.part4 import paired_patient
        s = "Has 'Webbed neck'; Noonan syndrome 1 shows this in ~40% of cases [K2]."
        self.assertEqual([x.id for x in paired_patient(s, self.pack)], ["P1"])
        self.assertEqual(paired_patient("Webbed neck is present [P1, K2].", self.pack), [])

    def test_disease_name_is_not_a_claim(self):
        # "due to" inside the disease's own name is not causal wording, and a disease named like the finding still
        # names it (template sentences for such diseases were hidden before)
        from onco.part4 import check_trace
        case, orig = type("C", (), {})(), self.r.terms
        self.r.terms = lambda c, absent=False: [] if absent else ["HP:0000465"]
        try:
            for name in ("Webbed neck syndrome due to X deficiency", "Webbed neck"):
                s = f"The patient has a webbed neck, which {name} shows in ~40% of cases [P1, K2]."
                kept, removed = check_trace({"supports": [s]}, self.pack, self.r, case, [name])
                self.assertFalse(removed, (name, removed))
            s = "The patient has a webbed neck, which is due to Noonan syndrome 1 [P1, K2]."
            kept, removed = check_trace({"supports": [s]}, self.pack, self.r, case, ["Noonan syndrome 1"])
            self.assertTrue(removed)          # causal wording outside the name is still removed
        finally:
            self.r.terms = orig

    def test_prompt_v4_names_the_disease_and_its_sentences_pass(self):
        # one model left 'Immunodeficiency 124' out of its supports sentences; prompt v4 asks for the name every time
        import grounding as g
        from onco.part4 import Item, check_trace
        d = "OMIM:611291"
        name = self.r.db.names[d]
        pack = {"P1": Item("P1", "patient", "Patient: 'Webbed neck' is present", "HP:0000465", "present"),
                "K1": Item("K1", "knowledge", f"Has 'Webbed neck'; {name} shows this in ~50% of cases. LR 5.00",
                           "HP:0000465", role="for", freq=.5, lr=5.0)}
        v3, v4 = (f(self.r, d, .3, pack, None) for f in (g.make_prompt_v3, g.make_prompt_v4))
        self.assertIn(f"name the disease ({name}) in every sentence", v4)
        self.assertNotIn("in every sentence, exactly as", v3)
        self.assertEqual(v3.replace(v4, ""), v3)          # v3 itself is unchanged by v4
        s = f"The patient has a webbed neck, which {name} shows in ~50% of cases [P1, K1]."
        case, orig = type("C", (), {})(), self.r.terms
        self.r.terms = lambda c, absent=False: [] if absent else ["HP:0000465"]
        try:
            kept, removed = check_trace({"supports": [s]}, pack, self.r, case, [name])
        finally:
            self.r.terms = orig
        self.assertFalse(removed, removed)


@unittest.skipUnless((Path(__file__).parent / "data/kb/hp.obo").exists(), "needs data/kb")
class TestImageConsensus(unittest.TestCase):
    """Kind check, consensus of several descriptions and the body-part filter (onco.images), with a fake model."""
    @classmethod
    def setUpClass(cls):
        from onco.engine import Engine
        cls.ont = Engine(log=lambda *a: None).ont

    def fake(self, kind, replies):
        class Fake:
            model, extra = "fake", {}
            def chat(s, user, system="", images=()):
                if user.startswith("What kind of medical image"):
                    return kind
                return replies[s.extra.get("seed", 0)]
        return Fake()

    def reply(self, *items):
        return json.dumps({"findings": [], "checklist": {str(i): v for i, v in enumerate(items, 1)}})

    def test_kind_consensus_and_region(self):
        from onco import images as im
        img = Path(tempfile.mkdtemp()) / "a.png"
        img.write_bytes(b"x")
        imgs = [{"path": str(img), "modality": "CT"}]
        items = [{"id": "HP:0100631", "name": "Neoplasm of the adrenal gland"},
                 {"id": "HP:0100013", "name": "Neoplasm of the breast"},
                 {"id": "HP:0000107", "name": "Renal cyst"}]
        # a skin photograph in the scan section is not described
        res = im.describe(self.fake("photo", {}), "scan", imgs, items=items, samples=3)
        self.assertFalse(res.parsed)
        self.assertIn("photograph", res.error)
        # adrenal mass in all 3 descriptions, breast mass in all 3, renal cyst in only 1
        llm = self.fake("radiology", {0: self.reply("present", "present", "present"),
                                      1: self.reply("present", "present", "cannot assess"),
                                      2: self.reply("present", "present", "cannot assess")})
        res = im.describe(llm, "scan", imgs, items=items, samples=3)
        self.assertEqual(len(res.samples), 2)
        llm2 = self.fake("radiology", {k: self.reply("present", "absent", "absent") for k in range(3)})
        res2 = im.describe(llm2, "scan", imgs, items=items, samples=3)
        self.assertEqual(im.findings(res2, lambda t: [], self.ont)[1], [])          # absent only with a region
        self.assertIn("HP:0000107", im.findings(res2, lambda t: [], self.ont, region="kidney")[1])
        present, absent, _ = im.findings(res, lambda t: [], self.ont, region="adrenal")
        self.assertEqual(res.agree, (2, 3))
        self.assertIn("HP:0100631", present)           # agreed, and in the adrenal
        self.assertNotIn("HP:0000107", present)        # only 1 of 3
        self.assertNotIn("HP:0100013", present)        # agreed, but names another place
        self.assertIn("HP:0100013", res.dropped)
        # one description: no consensus, nothing dropped without a region
        present, _, _ = im.findings(im.describe(llm, "scan", imgs, items=items, samples=1), lambda t: [], self.ont)
        self.assertEqual(set(present), {"HP:0100631", "HP:0100013", "HP:0000107"})

    def test_failures_are_explained_and_example_figures_skip_the_kind_check(self):
        from hoofbeats.llm import QuotaExhausted
        from onco import images as im
        img = Path(tempfile.mkdtemp()) / "a.png"
        img.write_bytes(b"x")
        imgs, asked = [{"path": str(img), "modality": "Other"}], []

        class Busy:
            model, extra = "fake", {}
            def chat(s, user, system="", images=()):
                raise QuotaExhausted("fake: still rate-limited after 6 tries: quota exceeded")
        res = im.describe(Busy(), "skin", imgs, samples=1)
        self.assertEqual(res.error, "the image model's rate limit was reached; try again in a minute")
        self.assertIn("daily limit", im.why_failed(QuotaExhausted("fake: daily free-tier quota used up")))
        self.assertIn("check the model name", im.why_failed(RuntimeError("gemini-x: HTTP 404 not found")))
        self.assertIn("could not be reached", im.why_failed(RuntimeError("m: no reply within 300 s")))

        class Counting:
            model, extra = "fake", {}
            def chat(s, user, system="", images=()):
                asked.append(user[:30])
                return "photo" if user.startswith("What kind") else json.dumps({"findings": []})
        im.describe(Counting(), "skin", imgs, samples=1, check_kind=False)
        self.assertEqual(len(asked), 1)                # one request: no kind check, one description
        im.describe(Counting(), "skin", imgs, samples=1)
        self.assertEqual(len(asked), 3)                # the kind check runs for uploaded images


@unittest.skipUnless((Path(__file__).parent / "data/kb/hp.obo").exists(), "needs data/kb")
class TestOncoSynonyms(unittest.TestCase):
    def test_breast_cancer_wording_is_read_as_breast_carcinoma(self):
        from onco.reader import case_from_text
        obo = str(Path(__file__).parent / "data/kb/hp.obo")
        read = lambda t: case_from_text(t, obo=obo).present
        self.assertIn("HP:0003002", read("Core biopsy showed invasive mammary carcinoma."))
        self.assertIn("HP:0003002", read("Invasive lobular carcinoma of the left breast."))
        self.assertIn("HP:0003002", read("She had breast adenocarcinoma at 35."))
        self.assertNotIn("HP:0003002", read("Pancreatic ductal carcinoma."))     # ductal is not only breast

    def test_reader_version_follows_its_word_lists(self):
        import os
        from onco import reader
        f = Path(reader.__file__).with_name("tumour_synonyms.tsv")
        before, st_ = reader.version(), f.stat()
        try:
            os.utime(f, ns=(st_.st_atime_ns, st_.st_mtime_ns + 1_000_000_000))   # as if the list was edited
            self.assertNotEqual(reader.version(), before)
        finally:
            os.utime(f, ns=(st_.st_atime_ns, st_.st_mtime_ns))
        self.assertEqual(reader.version(), before)

class TestPairedReferral(unittest.TestCase):
    def test_mcnemar_and_paired_interval(self):
        from onco.numbers import _boot_diff, _mcnemar
        a = [True] * 10 + [False] * 10
        b = [True] * 5 + [False] * 15
        x, y, p = _mcnemar(a, b)
        self.assertEqual((x, y), (5, 0))
        self.assertAlmostEqual(p, 2 / 2 ** 5)                     # exact: 2 x (1/2)^5
        self.assertEqual(_mcnemar(a, a)[2], 1.0)
        lo, hi = _boot_diff(a, b, [i % 4 for i in range(20)])
        self.assertTrue(0 <= lo <= 25 <= hi <= 50)                # the observed difference is 25 points


class TestReview(unittest.TestCase):
    def test_operating_points(self):
        from onco.review import roc, sens_at, relative_screen
        from onco.notes import auc
        pos, neg = np.array([0.9, 0.8, 0.7, 0.2]), np.array([0.6, 0.3, 0.1, 0.05])
        sp, se = roc(pos, neg)
        self.assertEqual((sp[0], se[0]), (1.0, 0.0))
        self.assertEqual((sp[-1], se[-1]), (0.0, 1.0))
        self.assertAlmostEqual(sens_at(pos, neg, 1.0), 0.75)       # three positives above every negative
        self.assertAlmostEqual(sens_at(pos, neg, 0.875), 0.75)      # between the points (0.75, 1.0) and (0.75, 0.75)
        self.assertAlmostEqual(auc(pos, neg), 14 / 16)
        self.assertTrue(relative_screen("Her mother had breast cancer at 40.")[0])
        self.assertFalse(relative_screen("There was no family history of cancer.")[0])
        self.assertTrue(relative_screen("There was no family history of cancer.")[1])


class TestTumourAges(unittest.TestCase):
    def test_finding_ages_follow_the_narrative(self):
        from onco.reader import finding_ages
        text = ("A 28-year-old woman presented with a phyllodes tumor. At age 29 she noticed a breast mass. Biopsy "
                "showed invasive carcinoma. Her mother had sarcoma at age 40. She developed leiomyosarcoma.")
        ages = finding_ages(text, {"A|present": "phyllodes tumor", "B|present": "breast mass",
                                   "C|present": "invasive carcinoma", "D|present": "leiomyosarcoma",
                                   "E|absent": "carcinoma"})
        self.assertEqual(ages, {"A": 28, "B": 29, "C": 29, "D": 29})   # the mother's age does not carry over

    def test_family_rules_use_the_tumour_age(self):
        from onco.family import rules
        par = {"HP:0003002": set()}
        ont = type("O", (), {"ancestors": lambda self, t: {t} | par.get(t, set()), "name": lambda self, t: t})()
        names = lambda ages: [r["rule"] for r in rules(ont, ["HP:0003002"], [], 28, ages) if r["rule"].startswith("Chompret")]
        self.assertEqual(names({}), ["Chompret (Li-Fraumeni)"])           # breast cancer before 31
        self.assertEqual(names({"HP:0003002": 35}), [])                    # diagnosed at 35, though she is 28 now


class TestLlmNames(unittest.TestCase):
    def test_model_tags_keep_runs_apart(self):
        from onco.numbers import model_tag
        self.assertEqual(model_tag("Qwen-Qwen2.5-7B-Instruct-criteria-keep"), "")      # the default baseline
        self.assertEqual(model_tag("Qwen-Qwen2.5-32B-Instruct-AWQ-criteria-keep"), "QwenThreeTwoB")


class TestGeneConditioning(unittest.TestCase):
    def test_gene_diseases_first_in_score_order(self):
        from onco.engine import with_gene
        s = np.array([100.0, 3.0, 2.0, -50.0])
        hit = np.array([False, True, False, True])
        order = list(np.argsort(-with_gene(s, hit), kind="stable"))
        self.assertEqual(order, [1, 3, 0, 2])                     # the gene's diseases first, each group by score
        np.testing.assert_array_equal(with_gene(s, np.zeros(4, bool)), s)


class TestEhr(unittest.TestCase):
    def test_bundles_round_trip(self):
        # every published example is written as FHIR and read back with the parent repo's client
        import tempfile
        from onco import ehr
        names = {"HP:0002666": "Pheochromocytoma"}
        with tempfile.TemporaryDirectory() as d:
            for ex in sorted((Path(__file__).resolve().parent / "examples/published").glob("*.json")):
                (Path(d) / ex.name).write_text(json.dumps(ehr.to_bundle(ex, names)))
            srv = ehr.BundleServer(Path(d))
            people = ehr.patients(ehr.BUNDLED, srv)
            self.assertEqual(len(people), len(list((Path(__file__).resolve().parent / "examples/published").glob("*.json"))))
            case, info, errors = ehr.import_case(ehr.BUNDLED, "hb-men2a", srv)
            self.assertEqual(errors, [])
            self.assertEqual(info["example"], "examples/published/men2a.json")
            self.assertNotIn("note_text", case)          # coded findings are findings, not note text
            self.assertIn({"id": "HP:0002666", "status": "present"}, case["hpo_terms"])
            case, info, _ = ehr.import_case(ehr.BUNDLED, "hb-li-fraumeni", srv)
            self.assertEqual(info["read"]["notes"], 1)
            self.assertTrue(case["note_text"].startswith("Clinical note (Case report):"))
            case, info, _ = ehr.import_case(ehr.BUNDLED, "hb-carney-complex", srv)
            self.assertEqual(info["read"]["images"], 1)
            self.assertTrue(case["media"][0]["url"].startswith("examples/published/figures/"))
            self.assertEqual(srv("GET", ehr.BUNDLED + "/Patient/nobody")[0], 404)

    def test_example_age_does_not_drift(self):
        # the bundle's birthDate counts back from the day it was written; the age shown is the report's
        from onco import ehr
        self.assertEqual(ehr.example_age("examples/published/li_fraumeni.json"), 28)
        case, _, _ = ehr.import_case(ehr.BUNDLED, "hb-li-fraumeni", ehr.BundleServer(ehr.ROOT / "examples/fhir"))
        self.assertEqual(case["age"], 28)


@unittest.skipUnless((Path(__file__).parent / "data/kb/hp.obo").exists(), "needs data/kb")
class TestPublishedExampleFiles(unittest.TestCase):
    def test_cli_reads_the_example_format(self):
        from onco.cases import read_case
        from onco.kb import Ontology
        c = read_case(Path(__file__).resolve().parent / "examples/published/men2a.json",
                      Ontology(Path(__file__).resolve().parent / "data/kb/hp.obo"))
        self.assertTrue(c.present)
        self.assertTrue(c.truth)
        self.assertTrue(c.papers)


if __name__ == "__main__":
    unittest.main()
