# Hoofbeats oncology

Cancer predisposition screening from a patient's findings, with every explanation checked against its evidence.

**Live demo:** [hoofbeats-oncology.streamlit.app](https://hoofbeats-oncology.streamlit.app/) &nbsp;·&nbsp; **Video:** VIDEO_URL

> Research prototype, not for clinical use. Do not enter real patient data. All examples are de-identified
> published patients (Phenopacket Store) or synthetic notes.

Given a clinical note or a list of HPO findings, Hoofbeats oncology:

1. **Reads the note** into HPO findings, tumours, relatives and tumour test results, each with the words it came from.
2. **Ranks about 8,500 rare diseases**, 304 of them cancer predisposition syndromes (CPS), with calibrated
   probabilities, and groups the syndromes into families with their germline genes.
3. **Decides whether to suggest genetics review.** It checks published testing criteria (tumour-alone rules such as
   pheochromocytoma at any age, Revised Bethesda, PREMM5, Chompret-style family rules, the Jongmans checklist,
   diagnostic criteria for NF1, TSC, NF2, BHD, HLRCC and Gorlin) and the share of probability on CPS. Each reason
   names its source.
4. **Explains each disease with checked sentences.** Every sentence cites patient (P) and knowledge (K) evidence
   items. Checks remove sentences with wrong citations, wrong numbers, dropped qualifiers, certainty or risk
   wording, unsupported tumours, genes not of the disease, or citations of the patient's own paper.
5. **Suggests the next tests.** It shows the tests that best tell the leading cancer syndromes apart, with their
   effort. A test result or a gene result can be entered, and the diagnosis updates; a disease confirmed by a
   reported gene moves to the top, labelled "Fits the reported gene".
6. **Reads images, if any.** Scans, pathology slides, blood films, skin photographs, endoscopy and eye images each
   have their own prompt. Each section is checked to be the right kind of image, described 3 times (findings kept
   when 2 agree), and limited to what that image and body part can show (`onco/README.md`, Images).

The patient's own paper is removed before scoring, so a published example cannot copy its answer from its source.

## Run it

```
pip install -r requirements.txt
streamlit run streamlit_app.py
```

The first start downloads HPO (2026-09-01) and Phenopacket Store (0.1.27) into `data/`, about 70 MB. Set
`PUBLIC_DEMO=1` to show the do-not-enter-patient-data banner. Command-line use, evaluation runs and the file
layout are in [onco/README.md](onco/README.md).

## EHR integration (SMART on FHIR)

The published examples are also held as FHIR R4 records in `examples/fhir/` (Patient, the case text as a clinical
note, curated findings as problem-list conditions with their HPO codes, the paper's figures as Media). Each example
card opens its patient by reading that record with the parent repo's SMART on FHIR client (`hoofbeats/fhir.py`, the
same code an Epic launch uses), and keeps the patient's paper out of the knowledge base. The records hold only what
each source publishes; age and sex come from its phenopacket.

```
python scripts/make_fhir_bundles.py                                   # rewrite examples/fhir/ from examples/published/
docker run -p 8080:8080 hapiproject/hapi:latest                       # a local FHIR server (optional)
python scripts/make_fhir_bundles.py --load http://localhost:8080/fhir # load the records into it
EHR_FHIR_BASE=http://localhost:8080/fhir streamlit run streamlit_app.py
```

Without `EHR_FHIR_BASE` the app answers the same FHIR requests from the bundled files, so the public demo needs no
server; with it, the cards read from that server and a patient list appears on the first page. For an EHR launch (an EHR, or a SMART sandbox that simulates one, opens the app with `iss` and `launch`),
register the app's URL as launch URL and redirect URI and set `SMART_CLIENT_ID` (and `SMART_CLIENT_SECRET` for a
confidential client), `SMART_REDIRECT_URI` (the app's URL) and `SMART_ALLOWED_ISS` (the FHIR base URLs to accept).
With `PUBLIC_DEMO=1` only sandbox hosts listed in `EPIC_SANDBOX_HOSTS` are accepted. No real EHR has been connected.

## Results

- **Ranking and referral** (held-out published patients): [onco/README.md](onco/README.md#results-hpo-2026-09-01-phenopacket-store-0127)
  and `results/evaluation.md`.
- **Checked explanations, model-written** (prompt v3, labelled S/U by team members blind to the checks' decisions).
  **fresh2** is held out from the design of the checks; **fresh** was used to design some of them.

  | | Qwen2.5-7B, fresh2 | Phi-3.5-mini, fresh2 | Qwen2.5-7B, fresh | Phi-3.5-mini, fresh |
  |---|---|---|---|---|
  | sentences | 294 | 242 | 243 | 212 |
  | unsupported as written | 9 (3.1%) | 59 (24.4%) | 18 (7.4%) | 53 (25.0%) |
  | unsupported caught by the checks | 9 / 9 | 58 / 59 | 18 / 18 | 51 / 53 |
  | unsupported among sentences shown (95% upper bound) | 0 / 279 (≤ 1.1%) | 1 / 176 (≤ 2.7%) | 0 / 225 (≤ 1.3%) | 2 / 158 (≤ 3.9%) |
  | supported sentences removed | 6 | 8 | 0 | 3 |

  Agreement between labellers (fresh): Qwen κ = 1.00 on 50 sentences; Phi κ = 0.53 on all 212, the disagreements
  coming mostly from two labelling rules (`results/llm_onco/labels/phi_agreement.md`). fresh2, Qwen: 286 of 294
  sentences (97.3%), κ = 0.62; with the second labeller as the reference, 4 of 279 shown are unsupported (≤ 3.3%),
  three of them incomplete rather than wrong (`results/llm_onco/labels/fresh2_qwen_agreement.md`). fresh2 Phi has
  one labeller. Details: `results/llm_onco/fresh2_results.md`. Which check catches what: `results/ablation_part4_onco.md`.
  Speed: about 0.1-0.2 s per patient end to end once the server is running (the first patient also loads the test catalog, about 5 s); checks about 0.2 ms per sentence (`results/speed_onco.md`).

- **Planted errors** (templated wrong sentences on held-out patients): 601 / 601 removed, 181 / 181 correct
  sentences kept; an NLI model alone (`cross-encoder/nli-deberta-v3-base`) removes 361 / 601. Details:
  `results/adversarial_onco_fresh.md`, `scripts/llm_part4_onco.py`, `scripts/score_part4_labels.py`,
  `results/llm_onco/labels/`.

## Repository

| path | what |
|---|---|
| `streamlit_app.py` | the demo app |
| `onco/` | oncology engine, referral criteria, evidence checks (`part4.py`), next tests (`tests_next.py`) |
| `hoofbeats/` | the parent system: note reader, ranker, test catalogue, follow-up |
| `scripts/`, `results/` | evaluation scripts and their outputs |
| `README_hoofbeats.md` | the parent rare-disease system (Hoofbeats), on which this demo is built |

## Data and licence

HPO (hpo.jax.org), Phenopacket Store (Monarch Initiative), MAxO and LOINC2HPO; downloaded or included under their
own licences. Code: GPL-3.0.
