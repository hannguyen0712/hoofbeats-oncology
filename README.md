# Hoofbeats oncology

Cancer predisposition screening from a patient's findings, with every explanation checked against its evidence.

**Demo website:** [hoofbeats-oncology.streamlit.app](https://hoofbeats-oncology.streamlit.app/) &nbsp;·&nbsp; **Video:** [youtube.com/watch?v=v24xGZNWZvI](https://www.youtube.com/watch?v=v24xGZNWZvI)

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

## Data sources, citations and licences

The code is released under GPL-3.0. Data files keep their own licences, listed below; the GPL does not apply to them.

## Data sources, citations and licences

The code is released under GPL-3.0. Data files keep their own licences, listed below; the GPL does not apply to them.

### Datasets and knowledge bases

| Source | Used for | Cite | Licence / terms |
|---|---|---|---|
| Human Phenotype Ontology (HPO) 2026-09-01 and annotations (`hp.obo`, `phenotype.hpoa`, `genes_to_disease.txt`) | Findings vocabulary, disease profiles, genes | Gargano et al., *The Human Phenotype Ontology in 2024: phenotypes around the world*, Nucleic Acids Res 52(D1):D1333–D1346, 2024 | [HPO licence](https://human-phenotype-ontology.github.io/license.html): free to use; do not modify; show the version |
| OMIM® disease identifiers and names (via the HPO annotations) | The 8,465 ranked diseases | Online Mendelian Inheritance in Man, OMIM®. McKusick-Nathans Institute of Genetic Medicine, Johns Hopkins University, Baltimore, MD. https://omim.org/ | No OMIM files are redistributed; see OMIM's terms of use |
| Orphanet / Orphadata nomenclature pack and ICD-10 mapping (`data/kb/`) | Disease links and parent-system mapping | Orphanet: an online database on rare diseases and orphan drugs. INSERM, 1997. https://www.orpha.net | Orphadata, CC BY 4.0 |
| Phenopacket Store 0.1.27 | Similar published patients, published examples, held-out evaluation | Danis et al., *A corpus of GA4GH phenopackets: case-level phenotyping for genomic diagnostics and discovery*, HGG Advances 6(1):100371, 2025 | See the [phenopacket-store](https://github.com/monarch-initiative/phenopacket-store) repository |
| Medical Action Ontology (MAxO) annotations | Diagnostic tests for findings | Carmody et al., *The Medical Action Ontology: a tool for annotating and analyzing treatments and clinical management of human rare disease*, Med 4(12), 2023 | CC BY 4.0 |
| LOINC2HPO annotations | Lab tests mapped to HPO findings | Zhang et al., *Semantic integration of clinical laboratory tests from electronic health records for deep phenotyping and biomarker discovery*, npj Digit Med 2:32, 2019 | See the LOINC notice below |
| NCBI Genetic Testing Registry (GTR) | Gene panels and test links | Rubinstein et al., *The NIH Genetic Testing Registry*, Nucleic Acids Res 41(D1):D925–D935, 2013 | NCBI data; see NCBI policies |
| NCI TP53 Database R21 (Jan 2025) | TP53 carrier cohort (`results/cancer_sets/tp53_cases.csv`) | de Andrade et al., *The TP53 Database: transition from the International Agency for Research on Cancer to the US National Cancer Institute*, Cell Death Differ 29:1071–1073, 2022 | See https://tp53.cancer.gov |
| PMC-Patients | Fresh and development case reports (evaluation only) | Zhao et al., *A large-scale dataset of patient summaries for retrieval-based clinical decision support systems*, Sci Data 10:909, 2023 | CC BY-NC-SA 4.0 |
| MultiCaRe | Case reports and figures (evaluation only) | Nievas Offidani and Delrieux, *Dataset of clinical cases, images, image labels and captions from open access case reports from PubMed Central (1990–2023)*, Data in Brief 52:110008, 2024; doi:10.5281/zenodo.10079370 | Whole dataset CC BY-NC-SA; individual items carry their own article licence |
| MedPix® (U.S. National Library of Medicine), via MedPix 2.0 | Image evaluation (`results/calib/`, `results/compare/`; case IDs, titles and disease codes only) | Siragusa et al., *MedPix 2.0: a comprehensive multimodal biomedical data set for advanced AI applications with retrieval augmented generation and knowledge graphs*, Data Science and Engineering, 2025 | See MedPix and MedPix 2.0 terms |
| Carrier cancer risks | Tumor-age and pedigree terms | TP53: Mai et al., Cancer 122(23):3673–3681, 2016. Lynch genes: Dominguez-Valentin et al. (Prospective Lynch Syndrome Database), Genet Med 22(1):15–25, 2020. BRCA1/2: Antoniou et al., Am J Hum Genet 72(5):1117–1130, 2003 | Published estimates |
| SEER | Background cancer incidence by site and age | Surveillance, Epidemiology, and End Results (SEER) Program, National Cancer Institute. www.seer.cancer.gov | Public statistics |
| Published case reports (PubMed Central open-access subset) | Demo examples, their text and figures (`examples/published/`) | Each example shows its PMID and article licence in the app | Per article (CC BY or CC BY-NC) |

**Derived files.** Evaluation files built from PMC-Patients or MultiCaRe (`results/cancer_sets/notes_*`,
`results/llm_referral/`, `results/images_multicare/`, `results/adversarial_onco_fresh.*`) include short excerpts
of those reports. They are under CC BY-NC-SA, for non-commercial use only.

**Example images.** The Carney complex example and Figure 1 of the paper show clinical photographs from the open-access
case report PMID 39050568 (CC BY), reproduced with credit to its authors. Each other example's figures carry the
licence of their source article.

### Models

| Model | Used for | Licence |
|---|---|---|
| Qwen2.5-7B-Instruct, Qwen2.5-32B-Instruct (AWQ) | Language-model referral baseline; explanation sentences | Apache 2.0 |
| Phi-3.5-mini-instruct | Explanation sentences (evaluation) | MIT |
| Qwen2.5-VL-7B-Instruct | Image findings on MultiCaRe figures | Apache 2.0 |
| Qwen3.5-9B | Image findings on MedPix cases | See its model card |
| cross-encoder/nli-deberta-v3-base | NLI baseline for the sentence checks | See its model card |
| Gemini 3.6 Flash (Google, via the Gemini API) | Image findings on the public demo only; not used in any evaluation | Proprietary; used under the Gemini API terms of service |

All evaluation runs used locally hosted models. The public demo sends uploaded images to Gemini 3.6 Flash, so it should not receive identifiable data.

### Notices

**HPO.** This service is using the Human Phenotype Ontology (version 2026-09-01). Find out more at https://hpo.jax.org.

**LOINC.** This material contains content from LOINC (http://loinc.org). LOINC is copyright © Regenstrief Institute,
Inc. and the Logical Observation Identifiers Names and Codes (LOINC) Committee and is available at no cost under the
license at http://loinc.org/license. LOINC® is a registered United States trademark of Regenstrief Institute, Inc.

**Credentialed data.** The oncology demo and the paper's evaluations use no credentialed-access data. The parent
system (`README_hoofbeats.md`) can learn common-disease lab profiles from MIMIC-IV. No MIMIC data or MIMIC-derived
files are included in this repository; obtain them from PhysioNet under its terms (credentialed access and a data use
agreement for the full database).
