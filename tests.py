import json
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
        (d / "phenotype.hpoa").write_text(HEAD + "".join(f"{a}\t{b}\t\t{c}\t{r}\tPCS\t\t{f}\t\t\tP\tx\n" for a, b, c, r, f in ROWS))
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
