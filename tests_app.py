"""Click-through tests of the Streamlit app (streamlit_app.py).

They drive the app the way a user does, through Streamlit's AppTest, and check that every page and action
still works: the examples, manual entry and its validation, the results page, removing and restoring findings,
picking and ruling out diseases, entering test and gene results, the evidence page, the try-to-break panel and the validation page.

Needs the data in data/ (python -m onco download).  Run:  python tests_app.py
"""
import os
import re
import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent
APP = str(ROOT / "streamlit_app.py")
for _k in ("VISION_MODEL", "VISION_ENDPOINT", "GEMINI_API_KEY"):     # no image model: the tests do not depend on one
    os.environ.pop(_k, None)
EXAMPLES = ["li_fraumeni", "carney_complex", "men2a", "men1", "peutz_jeghers", "rhabdoid_predisposition"]
KINDS = ("markdown", "caption", "text", "info", "warning", "success", "error", "title", "header", "subheader",
         "expander", "tabs", "popover", "metric")


def new():
    return AppTest.from_file(APP, default_timeout=600).run()


def text(at):
    out = []
    for kind in KINDS:
        for e in getattr(at, kind, []):
            for attr in ("value", "label", "body"):
                v = getattr(e, attr, None)
                if isinstance(v, str):
                    out.append(v)
    return "\n".join(out)


def button(at, label=None, prefix=None, key=None):
    for b in at.button:
        if (key and b.key == key) or (label and b.label == label) or (prefix and b.label.startswith(prefix)):
            return b
    raise AssertionError(f"no button {label or prefix or key!r}; have {[b.label for b in at.button]}")


def has_button(at, label=None, prefix=None):
    return any((label and b.label == label) or (prefix and b.label.startswith(prefix)) for b in at.button)


def form_button(at, form_key):
    for b in at.get("button"):
        if getattr(b, "form_id", "") == form_key:
            return b
    raise AssertionError(f"no submit button in form {form_key!r}")


def ok(tc, at):
    tc.assertEqual([e.value for e in at.exception], [], "the app raised an exception")
    tc.assertNotIn("Something went wrong while analysing", text(at))


def open_example(name):
    at = new()
    button(at, key=f"ex-examples/published/{name}.json").click().run()
    return at


def results(name):
    at = open_example(name)
    button(at, "Find likely diagnoses").click().run()
    return at


class Landing(unittest.TestCase):
    def test_examples_listed_li_fraumeni_first(self):
        at = new()
        ok(self, at)
        keys = [b.key for b in at.button if (b.key or "").startswith("ex-")]
        self.assertEqual(keys, [f"ex-examples/published/{n}.json" for n in EXAMPLES])

    def test_validation_page_and_back(self):
        at = new()
        button(at, prefix="How well does").click().run()
        ok(self, at)
        self.assertIn("how well the cancer predisposition check works", text(at).lower())
        button(at, "Back").click().run()
        ok(self, at)
        self.assertTrue(has_button(at, prefix="How well does"))


class ManualEntry(unittest.TestCase):
    def test_patient_id_required(self):
        at = new()
        form_button(at, "patient").click().run()
        self.assertIn("Please enter a name for the record.", [e.value for e in at.error])

    def test_findings_required_then_search_and_results(self):
        at = new()
        at.text_input[0].input("Jane  Doe")              # widgets in a form are sent with its submit button
        at.number_input[0].set_value(34)
        at.selectbox[0].select("female")
        form_button(at, "patient").click().run()
        ok(self, at)
        self.assertTrue(has_button(at, "Find likely diagnoses"))
        self.assertEqual(at.session_state["form"]["name"], "Jane Doe")
        self.assertTrue(at.session_state["form"]["case_id"].startswith("patient-"))   # the name is not the ID
        self.assertIn("Patient Jane Doe", text(at))

        button(at, "Find likely diagnoses").click().run()
        self.assertIn("Please enter a note, some findings or an image.", [e.value for e in at.error])

        # findings are added from a search: every word typed starts a word of the finding or of a synonym
        at.text_input(key="find-q").input("thyr carc").run()
        names = [m.value.split(" <span")[0] for m in at.markdown]
        self.assertIn("Medullary thyroid carcinoma", names)           # words in any order, prefixes of words
        at.text_input(key="find-q").input("chromaffin").run()
        self.assertTrue(any("Pheochromocytoma" in m.value and "Chromaffin" in m.value for m in at.markdown))  # synonym
        at.text_input(key="find-q").input("birthmark").run()
        self.assertTrue(any(m.value.startswith("Cafe-au-lait spot") for m in at.markdown))    # lay term
        for q, hp in [("pheochromocytoma", "HP:0002666"), ("medullary thyroid", "HP:0002865"),
                      ("hyperparathyroidism", "HP:0000843")]:
            at.text_input(key="find-q").input(q).run()
            button(at, key=f"add-present-{hp}").click().run()
        self.assertEqual(at.session_state["find-q"], "")              # the box is cleared after each finding
        at.text_input(key="find-q").input("a").run()                 # many matches: listed in one scrolling box
        self.assertTrue(any("findings match; the first 150 are listed" in c.value for c in at.caption))
        self.assertEqual(sum(1 for x in at.button if x.key and x.key.startswith("add-present-")), 150)
        at.text_input(key="find-q").input("").run()
        at.text_input(key="find-q").input("pheochromocytoma").run()
        self.assertFalse(any(b.key == "add-absent-HP:0002666" for b in at.button))   # already chosen: not offered
        chips = at.get("button_group")[0]
        self.assertEqual(set(chips.value), {"Pheochromocytoma", "Medullary thyroid carcinoma", "Hyperparathyroidism"})
        button(at, "Find likely diagnoses").click().run()
        ok(self, at)
        a = at.session_state["assessment"]
        self.assertEqual(len(a["present"]), 3)
        self.assertIn("Multiple endocrine neoplasia", " ".join(d["name"] for d in a["combined"][:3]))
        self.assertIn("34-year-old", text(at))

    def test_note_findings_are_selected_and_can_be_unticked(self):
        at = new()
        at.text_input[0].input("Test Patient")
        form_button(at, "patient").click().run()
        at.text_area[0].input("Medullary thyroid carcinoma at 30 and a pheochromocytoma. No hypertension.").run()
        ok(self, at)
        pills = at.get("button_group")[0]
        self.assertIn("Medullary thyroid carcinoma", pills.options)
        self.assertIn("No hypertension", pills.options)
        self.assertEqual(set(pills.value), set(pills.options))            # all read findings start selected
        pills.set_value([o for o in pills.value if o != "No hypertension"]).run()
        button(at, "Find likely diagnoses").click().run()
        ok(self, at)
        a = at.session_state["assessment"]
        self.assertIn("Pheochromocytoma", [t["term"] for t in a["present"]])
        self.assertNotIn("Hypertension", [t["term"] for t in a.get("absent") or []])

    def test_back_from_findings_clears_the_record(self):
        at = open_example("men2a")
        button(at, "Back").click().run()
        ok(self, at)
        self.assertTrue(has_button(at, prefix="How well does"))
        self.assertEqual(at.session_state["form"]["example"], "")
        self.assertEqual(at.session_state["form"]["note"], "")
        self.assertIsNone(at.session_state["assessment"])

    def test_read_note_button_enabled_before_a_note(self):
        at = new()
        at.text_input[0].input("Test patient")
        form_button(at, "patient").click().run()
        ok(self, at)
        self.assertFalse(button(at, key="read-note").disabled)


class Examples(unittest.TestCase):
    def test_every_example_runs(self):
        for name in EXAMPLES:
            with self.subTest(name):
                at = results(name)
                ok(self, at)
                a = at.session_state["assessment"]
                self.assertTrue(a["present"])
                self.assertTrue(a["combined"])
                t = text(at)
                self.assertIn(a["combined"][0]["name"], t)
                self.assertTrue(has_button(at, "Start a new patient"))
                self.assertTrue(any(d.label for d in at.get("download_button")))


class LiFraumeni(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.at = results("li_fraumeni")

    def test_example_fills_the_form(self):
        f = self.at.session_state["form"]
        self.assertEqual((f["age"], f["sex"]), (28, "female"))
        self.assertIn("rhabdomyosarcoma", f["note"])

    def test_results(self):
        at = self.at
        ok(self, at)
        a, t = at.session_state["assessment"], text(at)
        self.assertEqual(a["flag"]["tier"], "criteria")
        self.assertIn("Refer", t)
        self.assertIn("Li-Fraumeni", a["combined"][0]["name"])
        self.assertIn("Diagnosis reported in the paper", t)
        self.assertIn("TP53", t)
        self.assertIn(f"{a['flag']['yield']['yield']:.0%}", t)
        self.assertIn(f"{a['flag']['yield']['yield'] / a['flag']['yield']['prior']:.1f}×", t)
        self.assertIn("daughter", t)
        self.assertIn("PMID", t)


class Actions(unittest.TestCase):
    def test_gene_demo_before_after_and_clear(self):
        at = results("li_fraumeni")
        button(at, "Add TP53: pathogenic").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["assessment"]["genes"], ["TP53"])
        self.assertIn("Before and after", text(at))
        self.assertIn("Li-Fraumeni", at.session_state["assessment"]["after_gene"][0]["name"])
        self.assertIn("Molecular evidence reported for", text(at))
        button(at, "Clear the results").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["assessment"]["genes"], [])
        self.assertTrue(has_button(at, "Add TP53: pathogenic"))

    def test_variant_that_fits_two_diseases_names_both(self):
        at = results("men2a")
        button(at, "Add RET: pathogenic").click().run()
        ok(self, at)
        a, t = at.session_state["assessment"], text(at)
        conf = [x for x in a["followup_status"] if x["status"] == "confirmed"]
        self.assertEqual(len(conf), 1)
        self.assertIn("Multiple endocrine neoplasia IIA", conf[0]["tied"])
        self.assertIn("Fits the variant, as does", t)
        self.assertIn("which the laboratory report tells apart", t)
        # the two diseases the variant fits come first, in that order
        self.assertEqual([d["name"] for d in a["combined"][:2]], [conf[0]["name"], conf[0]["tied"][0]])

    def test_note_that_contradicts_a_finding_is_shown(self):
        at = open_example("men2a")
        at.session_state["form"]["note"] = "The patient has no pheochromocytoma."
        at.run()
        button(at, "Find likely diagnoses").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["assessment"]["read"]["conflicts"], ["Pheochromocytoma"])

    def test_remove_and_restore_finding(self):
        at = results("men2a")
        n = len(at.session_state["assessment"]["present"])
        button(at, prefix="Remove").click().run()
        ok(self, at)
        self.assertEqual(len(at.session_state["assessment"]["read"]["dropped"]), 1)
        self.assertEqual(len(at.session_state["assessment"]["present"]), n - 1)
        button(at, "Restore all findings").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["assessment"]["read"]["dropped"], [])
        self.assertEqual(len(at.session_state["assessment"]["present"]), n)

    def test_pick_unpick_rule_out_undo(self):
        at = results("men1")
        top = at.session_state["assessment"]["combined"][0]
        case = at.session_state["assessment"]["case"]
        button(at, key=f"pick-{top['id']}").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["actions"][case]["picked"], top["id"])
        self.assertIn("Your pick", text(at))
        self.assertIn(f"To confirm or rule out", text(at))
        button(at, key=f"unpick-{top['id']}").click().run()
        self.assertIsNone(at.session_state["actions"][case]["picked"])
        button(at, key=f"rej-{top['id']}").click().run()
        ok(self, at)
        self.assertIn(top["id"], at.session_state["actions"][case]["rejected"])
        self.assertIn("Ruled out", text(at))
        button(at, key=f"undo-{top['id']}").click().run()
        ok(self, at)
        self.assertNotIn(top["id"], at.session_state["actions"][case]["rejected"])

    def test_enter_and_clear_test_result(self):
        at = results("carney_complex")
        sb = next(s for s in at.selectbox if s.label == "Test")
        test = sb.options[0]
        sb.select(test)
        next(r for r in at.radio if r.label == "Result").set_value("negative")
        form_button(at, "test_result").click().run()
        ok(self, at)
        self.assertEqual([x["test"] for x in at.session_state["spec"]["tests"]], [test])
        self.assertIn("Results entered and what they did", text(at))
        button(at, "Clear the results").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["spec"]["tests"], [])

    def test_test_result_needs_a_choice(self):
        at = results("carney_complex")
        form_button(at, "test_result").click().run()
        self.assertTrue(any("Choose a test and a result first" in e.value for e in at.error))

    def gene(self, at, genes, outcome, cls=None, zyg=None):
        ms = next(m for m in at.multiselect if m.label == "Gene or genes tested")
        for g in genes:
            ms.select(g)
        next(r for r in at.radio if r.label == "Outcome").set_value(outcome)
        if cls:
            next(s for s in at.selectbox if s.label == "Classification").select(cls)
        if zyg:
            next(s for s in at.selectbox if s.label == "Zygosity").select(zyg)
        form_button(at, "gene_result").click().run()
        ok(self, at)
        return at.session_state["assessment"]

    def test_enter_gene_result(self):
        at = results("men1")
        a = self.gene(at, ["MEN1"], "variant found", "pathogenic", "heterozygous")
        self.assertEqual(a["genes"], ["MEN1"])
        self.assertEqual([x["status"] for x in a["followup_status"] if x["status"] == "confirmed"], ["confirmed"])
        self.assertIn("Molecular evidence reported for", text(at))
        self.assertIn("added to the ranking", text(at))

    def test_vus_and_negative_panel(self):
        at = results("men1")
        a = self.gene(at, ["MEN1"], "variant found", "uncertain significance (VUS)")
        self.assertEqual(a["genes"], [])                          # a VUS is never used
        self.assertIn("Do not act on the variant of uncertain significance", text(at))
        a = self.gene(at, ["MEN1", "CDKN1B"], "no variant found")
        self.assertEqual(a["genes_negative"], ["MEN1", "CDKN1B"])
        self.assertIn("uninformative", text(at))

    def test_gene_result_needs_a_choice(self):
        at = results("men1")
        form_button(at, "gene_result").click().run()
        self.assertTrue(any("Choose the genes and the result first" in e.value for e in at.error))

    def test_tumour_result(self):
        at = results("men2a")
        sb = next(s for s in at.selectbox if s.label == "Tumour test and result")
        sb.select("SDHB immunohistochemistry (tumour): SDHB lost")
        form_button(at, "tumour_result").click().run()
        ok(self, at)
        a = at.session_state["assessment"]
        self.assertIn("SDHB loss in the tumour", [m["marker"] for m in a["flag"]["markers"]])
        self.assertEqual(a["flag"]["tier"], "criteria")
        self.assertIn("SDHB lost", text(at))

    def test_remove_one_result(self):
        # each entered result has its own remove button; removing one keeps the others
        at = results("men1")
        self.gene(at, ["MEN1"], "variant found", "pathogenic", "heterozygous")
        sb = next(s for s in at.selectbox if s.label == "Tumour test and result")
        sb.select("SDHB immunohistochemistry (tumour): SDHB lost")
        form_button(at, "tumour_result").click().run()
        ok(self, at)
        self.assertEqual(len(at.session_state["spec"]["tumour_results"]), 1)
        button(at, key="rm-tumour_results-0").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["spec"]["tumour_results"], [])
        self.assertEqual(len(at.session_state["spec"]["gene_results"]), 1)
        self.assertEqual(at.session_state["assessment"]["genes"], ["MEN1"])
        button(at, key="rm-gene_results-0").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["assessment"]["genes"], [])

    def test_status_reason_is_shown(self):
        # the reason for "Molecular evidence reported" is on the page, not only in a hover
        at = results("men1")
        a = self.gene(at, ["MEN1"], "variant found", "pathogenic", "heterozygous")
        why = next(x["why"] for x in a["followup_status"] if x["status"] == "confirmed")
        import html
        self.assertIn(html.escape(why)[:40], text(at))

    def test_images_without_a_model_are_kept(self):
        # no image model on this server: the images are kept, the page says why they were not described
        # (AppTest cannot upload a file, so the saved image is put in the form the way an upload leaves it)
        import os, tempfile
        for k in ("VISION_MODEL", "GEMINI_API_KEY"):
            os.environ.pop(k, None)
        png = Path(tempfile.mkdtemp()) / "scan.png"
        png.write_bytes(b"\x89PNG\r\n\x1a\n")
        at = open_example("men2a")
        at.session_state["form"]["images"] = {"scan": [{"path": str(png), "name": "scan.png", "when": "current",
                                                       "date": "", "modality": "CT"}]}
        button(at, "Find likely diagnoses").click().run()
        ok(self, at)
        self.assertEqual(len(at.session_state["form"]["images"]["scan"]), 1)
        self.assertIn("No image model is set up", text(at))

    def test_evidence_page_highlights_the_note(self):
        at = results("li_fraumeni")
        button(at, prefix="Show in the note").click().run()
        ok(self, at)
        self.assertTrue(any("<mark>" in m.value for m in at.markdown))
        button(at, "Back to the diagnosis").click().run()
        ok(self, at)
        self.assertTrue(has_button(at, "Start a new patient"))

    def test_edit_findings_keeps_them(self):
        at = results("men2a")
        n = len(at.session_state["form"]["present"])
        button(at, "Edit findings").click().run()
        ok(self, at)
        self.assertTrue(has_button(at, "Find likely diagnoses"))
        chips = at.get("button_group")[0]                 # the example's findings, shown and selected
        self.assertEqual(len(chips.value), n)

    def test_example_findings_are_chips_and_can_be_unticked(self):
        at = open_example("men2a")
        chips = at.get("button_group")[0]
        self.assertIn("Pheochromocytoma", chips.options)
        self.assertEqual(set(chips.value), set(chips.options))
        chips.set_value([o for o in chips.value if o != "Pheochromocytoma"]).run()
        button(at, "Find likely diagnoses").click().run()
        ok(self, at)
        self.assertNotIn("Pheochromocytoma", [t["term"] for t in at.session_state["assessment"]["present"]])

    def test_start_new_patient_clears(self):
        at = results("men2a")
        button(at, "Start a new patient").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["form"]["example"], "")
        self.assertIsNone(at.session_state["assessment"])
        self.assertTrue(has_button(at, prefix="How well does"))

    def test_try_to_break_catches_a_planted_mistake(self):
        at = results("li_fraumeni")
        self.assertTrue(any(e.label.startswith("Try to break") for e in at.expander))
        plant = next(r for r in at.radio if r.label == "Plant a mistake")
        plant.set_value("Change the number").run()
        button(at, key=next(b.key for b in at.button if (b.key or "").startswith("tc-b-"))).click().run()
        ok(self, at)
        self.assertTrue(at.error and at.error[0].value.startswith("Removed."))

    def test_model_written_explanation_is_checked(self):
        at = results("carney_complex")
        ok(self, at)
        self.assertTrue(any(e.label.startswith("Written by a language model") for e in at.expander))
        self.assertTrue(any("wrote these sentences" in c.value for c in at.caption))

    def test_back_to_findings_from_results_keeps_the_record(self):
        at = results("li_fraumeni")
        button(at, key="results-back").click().run()
        ok(self, at)
        self.assertEqual(at.session_state["page"], "clinical")
        self.assertEqual(at.session_state["form"]["example"], "examples/published/li_fraumeni.json")
        self.assertTrue(has_button(at, "Find likely diagnoses"))

    def test_validation_from_results_and_back(self):
        at = results("li_fraumeni")
        button(at, key="to-validation").click().run()
        ok(self, at)
        button(at, "Back").click().run()
        ok(self, at)
        self.assertTrue(has_button(at, "Start a new patient"))


class Ehr(unittest.TestCase):
    def test_li_fraumeni_reads_the_breast_carcinoma(self):
        # 'invasive mammary carcinoma' in the note (onco/tumour_synonyms.tsv); the saved analysis carries the reader version
        at = results("li_fraumeni")
        a = at.session_state["assessment"]
        self.assertIn("Breast carcinoma", [t["term"] for t in a["present"]])
        self.assertEqual(a["combined"][0]["name"], "Li-Fraumeni syndrome")
        self.assertGreater(a["combined"][0]["probability"], 0.3)
        self.assertTrue(at.session_state["spec"]["reader"])

    def test_example_cards_open_through_the_ehr(self):
        # a card reads the patient's FHIR record: note or problem list, age and sex, and the paper's figure
        at = open_example("men2a")
        ok(self, at)
        self.assertIn("Opened from the demo EHR over FHIR R4: 4 problem-list entries", text(at))
        self.assertEqual(at.session_state["form"]["example"], "examples/published/men2a.json")
        self.assertEqual((at.session_state["form"]["age"], at.session_state["form"]["sex"]), (20, "female"))
        at = open_example("carney_complex")
        self.assertIn("1 clinical note, 1 image", text(at))
        self.assertEqual(sum(len(v) for v in at.session_state["form"]["images"].values()), 1)
        self.assertNotIn("Open a patient from the EHR", text(new()))     # no second list of the same patients

    def test_fhir_server_picker_matches_the_example(self):
        # with EHR_FHIR_BASE set, patients are picked from that server; the same patient ranks the same
        from hoofbeats import fhir
        from onco import ehr
        saved = fhir.fetch
        fhir.fetch = ehr.BundleServer(ROOT / "examples" / "fhir", "http://localhost:8080/fhir")
        os.environ["EHR_FHIR_BASE"] = "http://localhost:8080/fhir"
        try:
            at = new()
            sb = at.selectbox(key="ehr-pick")
            sb.select_index(next(i for i, o in enumerate(sb.options) if "24331334" in o)).run()
            button(at, key="ehr-open").click().run()
            ok(self, at)
            self.assertIn("Opened from http://localhost:8080/fhir", text(at))
            button(at, "Find likely diagnoses").click().run()
            via_server = at.session_state["assessment"]["syndromes"][0]["name"]
        finally:
            fhir.fetch = saved
            os.environ.pop("EHR_FHIR_BASE", None)
        self.assertEqual(via_server, results("men2a").session_state["assessment"]["syndromes"][0]["name"])

    def test_smart_callback_reads_the_patient_in_context(self):
        # the EHR's sign-in returns to the app with a code: the token names the patient, who is read and opened
        from hoofbeats import fhir
        from onco import ehr
        srv = ehr.BundleServer(ROOT / "examples" / "fhir")
        os.environ.update(SMART_CLIENT_ID="demo", SMART_REDIRECT_URI="http://localhost:8501")
        saved = (fhir.exchange_code, fhir.fetch)
        fhir.exchange_code = lambda *a, **k: {"access_token": "t", "patient": "hb-li-fraumeni"}
        fhir.fetch = srv
        try:
            state = fhir.StateStore(ROOT / "results" / "smart_state").put(
                {"iss": ehr.BUNDLED, "verifier": "v", "token_endpoint": "https://x.invalid/token"})
            at = AppTest.from_file(APP, default_timeout=600)
            at.query_params["state"] = state
            at.query_params["code"] = "c"
            at.run()
            ok(self, at)
            self.assertEqual(at.session_state["page"], "clinical")
            self.assertEqual(at.session_state["form"]["age"], 28)
            self.assertIn("phyllodes", at.session_state["form"]["note"])
        finally:
            fhir.exchange_code, fhir.fetch = saved
            for k in ("SMART_CLIENT_ID", "SMART_REDIRECT_URI"):
                os.environ.pop(k, None)

    def test_launch_without_setup_says_so(self):
        os.environ.pop("SMART_CLIENT_ID", None)
        os.environ.pop("EPIC_CLIENT_ID", None)
        at = AppTest.from_file(APP, default_timeout=600)
        at.query_params["iss"] = "https://fhir.epic.com/interconnect-fhir-oauth/api/FHIR/R4"
        at.query_params["launch"] = "abc"
        at.run()
        self.assertIn("EHR launch is not set up", text(at))


if __name__ == "__main__":
    unittest.main(verbosity=2)
