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


if __name__ == "__main__":
    unittest.main()
