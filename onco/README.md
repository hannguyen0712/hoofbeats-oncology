# hoofbeats-oncology

Phenotype-first screening for cancer predisposition syndromes (CPS). This is a lean fork of
hoofbeats for cancer genetics. It keeps the parts that matter for a patient's findings and gene results, and adds an
oncology layer on top.

For each patient it reports:

- **Referral, in two tiers.** Tier 1, *refer*: a published criterion is met, with its source: a family-history
  criterion (Chompret, Amsterdam II-style, NCCN-style), a tumour result that points to a germline cause (mismatch
  repair deficiency, SDHB or SMARCB1/SMARCA4 loss, a DICER1 hotspot), a tumour testing guideline, or a whole-patient
  criterion below. Tier 2, *consider review*: no criterion, but 85% or more of the ranker's probability is on CPS.
  The earlier flag (1.4% of the probability on CPS) referred about two thirds of other tumour patients and is kept
  only for comparison.
- **Leading syndrome families.** The top CPS grouped into syndrome families, wherever they fall in the full
  differential, each with its catalogue entries, genes and HPO tumour annotations, marked present or absent in the
  patient. These are annotations, not lifetime risks.
- **Germline genes to consider.** Genes of the CPS in the top 10, widened to every syndrome in the same family
  (all Fanconi anemia groups, TSC1 with TSC2, all MEN types, all hereditary paraganglioma types).
- **Combined ranking.** The LIRICAL-style ranker, plus how well the patient matches each disease profile, plus the
  most similar published patient.
- **Ranker probabilities.** Each disease's probability, with evidence lines that cite their papers.
- **Next findings.** The findings that would best separate the leading diagnoses.
- **After a gene result.** The re-ranked list, once the reported gene is added to the combined ranking. The gene's
  own cancer predisposition syndromes are listed first, and its best three are added to the main list even when the
  findings alone left them out; non-cancer diseases of the gene are not added. When the follow-up confirms one, it
  moves to the top of the main list, labelled "Fits the reported gene", with its place on the findings alone.
- **Whole-patient criteria and PREMM5.** Two or more primary cancers, bilateral breast cancer, two tumours of one
  syndrome (MEN1, MEN2, VHL, breast and ovarian), polyp counts, the Jongmans checklist for children, and PREMM5 for
  Lynch syndrome. The published clinical diagnostic criteria for NF1, tuberous sclerosis, NF2-related
  schwannomatosis, Birt-Hogg-Dube, HLRCC, Gorlin syndrome, Carney complex (Stratakis 2001), ataxia-telangiectasia
  (ESID registry; cerebellar atrophy counted as well as hypoplasia) and dyskeratosis congenita (Vulliamy 2006) are
  counted from the findings, as major and minor features; counts and ages the findings cannot hold ("numerous
  cafe-au-lait spots", "freckling in the axilla", "a jaw cyst removed at the age of 8", "spotty pigmentation",
  "PPNAD") are read from the note. Hereditary diffuse gastric cancer (IGCLC 2020: diffuse-type gastric cancer or
  signet ring cells before 50, with cleft lip or palate, with lobular breast cancer, or with gastric or lobular
  breast cancer in a relative) and juvenile polyposis (WHO: juvenile polyps with more than five polyps, polyps in
  the stomach and the bowel, or a relative with polyps) are read from the note, since the findings cannot say
  "diffuse type" or "juvenile".
  Each is a tier 1 criterion, with its source.
- **Expected testing yield.** How much more likely a germline panel is to find a pathogenic variant than in
  unselected patients with cancer, from published yields updated by the tumour, age and family evidence below. It
  is shown as a ratio ("x2.2 that of unselected patients with cancer"), with the model's rate beside it, because the
  rate is only checked against published yields by cancer type, not calibrated on clinic patients.

Not for clinical use. This is a research tool built on open data.

## Setup

```
pip install -r requirements.txt
python -m onco download        # HPO v2026-09-01 and Phenopacket Store 0.1.27 -> data/ (--latest for the newest)
```

## Web app

```
pip install -r requirements.txt
streamlit run streamlit_app.py
```

The first start downloads HPO v2026-09-01 and Phenopacket Store 0.1.27 into `data/` (about 70 MB) unless they are
already there; `ONCO_DATA` points it elsewhere. It follows the main hoofbeats site: patient, findings (note, HPO
findings, genes, family history table) and diagnosis, with the cancer predisposition check, syndrome families, germline
genes, checked explanations and a gene result that updates the list. The six published examples are the main site's
(`examples/published/`, with the Carney complex note's findings as read by the main reader), and the evidence page shows
`results/evaluation.json` and the reviewed cases in `results/demo.json`. Notes are read for tumour results; findings
are read from the note too when the main hoofbeats repo is next to this one or in `HOOFBEATS_PATH`. Set
`PUBLIC_DEMO=1` to show the do-not-enter-patient-data banner.

To deploy on Streamlit Community Cloud: New app → this repository, branch `main`, main file `streamlit_app.py`,
Python 3.11 or later. It needs about 1.2 GB of memory and takes about 10 seconds to load once the data are downloaded.

## Images, next steps and follow-up

**Images** (`onco/images.py`). The findings page has one upload section per kind of image: CT, MRI, PET or
ultrasound; pathology slides (H&E and immunohistochemistry); blood smear or bone marrow; skin and body photographs;
endoscopy; eye examination. Upload what you have and skip the rest. Each section is described by its own prompt:

- a specialist role and what to go through, with oncology rules: count and size every tumour and say whether
  tumours are bilateral or multifocal (scans); call an immunohistochemistry protein lost only against a staining
  internal control (pathology); count blasts and name dysplasia (blood); count skin lesions of one kind (skin);
  estimate the polyp count (endoscopy, ACG: 10 or more adenomas raise a polyposis syndrome);
- a checklist from the leading syndromes: after a first analysis of the note, the features of the leading syndrome
  families that this kind of image can show (HPO annotations, most frequent first, taking turns between the
  syndromes) are asked one by one as present, absent or cannot assess. A scan is asked about places and
  appearances, never a histological type: a tumour type is asked as its most specific place-named HPO ancestor
  ("Renal cell carcinoma" as "Renal neoplasm", pheochromocytoma as "Neoplasm of the adrenal gland"), or by its own
  name only when that name gives the place ("Glomus jugular tumor"). Hormone levels and deficiencies are never asked
  of an image. Skin photographs are not asked about teeth or about tumours of the brain and spine that HPO also files
  under skin; eye images are not asked about the position of the eyes (a face photograph shows that). Features of
  several syndromes are asked together and the model is told most patients have none;
- tissue or body part (scans and pathology, optional): when given, tumours of other organs are left out of the
  checklist, so a kidney biopsy is not asked about osteosarcoma (`onco.images.REGIONS` maps the words; an
  unrecognised entry asks everything);
- prior scans: a scan section takes a prior study and its date, and each lesion is called new, larger, stable,
  smaller or resolved, with growth only at RECIST 1.1's threshold (20% and 5 mm);
- kind check: before describing, the model is asked what kind of image it is. A section whose images are clearly
  another kind (a CT uploaded as a skin photograph) is not described, and the page says where to upload it
  (`IMAGE_CHECK_KIND=0` turns this off);
- consensus: each section is described 3 times (the extra two at temperature 0.7 with a fixed seed) and only the
  findings at least 2 of them report with the same status are kept, checklist answers included (`IMAGE_SAMPLES`,
  `IMAGE_AGREE`; `IMAGE_SAMPLES=1` turns it off);
- cancer and body-part filter: a finding is kept only if this kind of image can show it (the section's HPO roots),
  and for scans and pathology with a tissue or body part, findings at another place are dropped, judged by the term
  and its parent terms (on a heart scan, peptic ulcer is under "Abnormality of the stomach" and is dropped);
- absent findings from images count only when a tissue or body part is entered: without one, nothing says which
  organs the image shows, and a vision model answers "absent" for organs outside it.

Free-text findings are read by the note reader; checklist answers become their HPO findings directly. Every image
finding counts at its section's reliability (likelihood ratio mixed toward 1, `onco.ranker.mix`): 20%, the share
of a small vision model's scan findings that matched the radiologist on MedPix in the parent repo. **Only the scan
value was measured; the other sections use it until they are measured on images of their own kind.** On cancer case
reports (MultiCaRe, below), 2-of-3 consensus did not reliably raise precision against the captions (all sections: 31% to 23% on dev, 16% to 19% on test); pathology 86% of 21
findings with one description against 67% of 6 with consensus on the dev half, 71% of 7 against 50% of 4 on the
locked test half; scan findings matched the captions 12 to 19% of the time on dev and 4% on test. Image findings
never meet a referral criterion and do not drive the profile or published-patient similarity (`onco.engine.trusted`).
The image model is `VISION_MODEL` at `VISION_ENDPOINT` (a model on this computer; real patients' images never leave
it), or Gemini's free tier when `PUBLIC_DEMO=1` and `GEMINI_API_KEY` are set (published or synthetic images only).
Without either, images are kept and the page says they were not described. Saved images are shown as thumbnails on
the findings page and in the Images tab, and a new or larger lesion on a scan compared with its prior is repeated at
the top of the results.

**Next steps** (`onco/followup.py`), in the order a clinic takes them: tumour tests for a tumour in the note or the
findings (mismatch repair immunohistochemistry or MSI, SDHB, INI1, BRG1, DICER1; MLH1 methylation or BRAF after
MLH1 loss), each with the share of abnormal results that are inherited; then the germline decision (a multigene
panel, leading family's genes first, when a criterion is met or most of the probability is on syndromes, sent with
the tumour test if both are due); then what a germline result means. The tests that tell the leading diseases apart
(MAxO, LOINC2HPO and `hoofbeats/resources/oncology_tests.tsv`) follow; they are worked out for the leading cancer
predisposition syndromes only, so a non-cancer disease shown in the list has no tests of its own.

**Results** (Enter a result: Germline, Tumour, Other test):

| result | what it does |
|---|---|
| pathogenic / likely pathogenic | the gene ranks its diseases first; zygosity picks the one that fits (heterozygous: dominant; homozygous or compound heterozygous: recessive). That disease is marked "molecular evidence reported: needs clinical review", the others of the gene "same gene, fits less", with surveillance from `hoofbeats/resources/surveillance.tsv` and cascade testing of relatives as the next step |
| uncertain significance (VUS), likely benign, benign | recorded, never used (Richards et al., Genet Med 2015); the next step says not to act on a VUS |
| no variant found (a gene or a whole panel) | the genes' diseases 10x less likely: an uninformative negative lowers, it does not rule out |
| abnormal tumour result | written into the note as a sentence the tumour result reader finds: a tier 1 referral criterion with its germline share and genes (MLH1 methylation or BRAF V600E: a sporadic explanation) |
| normal tumour result | recorded; less likely, not ruled out |
| other suggested test | positive marks its finding present, negative marks its findings absent |

Each entered result has its own remove button (✕) under "Results entered and what they did"; "Clear the results"
removes them all. The reason for a disease's status is written under its tag, not only in the hover text.

## Use

```
python -m onco assess examples/patient.json --html report.html --json report.json
python -m onco assess some_phenopacket.json
python -m onco demo            # six held-out published patients -> results/demo.json, results/review.html
python -m onco evaluate        # held-out evaluation -> results/evaluation.md, results/cases.csv
python -m unittest tests.py
```

A patient profile is JSON with HPO ids or exact HPO names and synonyms:

```json
{"id": "child-1", "age": "3 years", "sex": "female",
 "family_history": "mother: breast cancer at 31",
 "present": ["Adrenocortical carcinoma", "Choroid plexus carcinoma"],
 "absent": ["Macroglossia"], "genes": []}
```

`family_history` is scored: each relative's cancer counts like a finding of the patient's, weighted by the chance
the relative shares the cause (0.5 per degree of relationship for a dominant disease, by the disease's HPO mode of
inheritance) times 4, capped at 1. The weight was tuned on 704 TP53 database families in the parent repo and tested
on 714 others (Li-Fraumeni Top-10 19.6% → 35.7%). It can also be a list of `{"relative", "cancer", "age"}`.
Tumour results in `notes` are read with their tumour type and weighted by the published germline fraction in
`onco/tumour_markers.tsv`; they are tier 1 criteria and add their genes, but do not change the ranking
(`USE_MARKERS` in `onco/engine.py`). `age` (taken as the age at diagnosis) and `sex` feed the tumour-age evidence,
PREMM5 and the whole-patient criteria; the rest of `notes` is read for polyp counts, relatives and those criteria. A Phenopacket is read as it is. When a
patient comes from a published paper, its references are removed from the knowledge base before scoring (leakage
control).

## Tumour, age and family evidence

`onco/age_risk.tsv` (built by `scripts/build_age_risk.py`, which holds every cited input) gives, by age, how much
more often carriers develop each cancer than the population: Lynch syndrome by gene from the Prospective Lynch
Syndrome Database (Dominguez-Valentin et al., Genet Med 2020) against SEER incidence; BRCA1 and BRCA2 from Antoniou
et al. (Am J Hum Genet 2003); Li-Fraumeni from the first cancers of 286 TP53 carriers (Mai et al., Cancer 2016)
against the age distribution of all US cancers (SEER, `onco/population_cancers.tsv`). Three uses:

- **Tumour and age.** A cancer patient's tumour at their age gives a likelihood ratio for each gene, compared with
  other cancers at the same age. It is added to the combined ranking of the matching syndromes.
- **Pedigree.** Each relative's cancers are scored the same way and weighted by the chance that relative carries the
  patient's variant, under dominant inheritance from either parent; relatives on one side of the family support the
  variant coming from that side. Relatives are read from notes too, with degree, side and age.
- **Expected yield.** 13.3% of unselected adults with cancer carry a pathogenic variant (INTERCEPT; odds x1.38 below
  50) and 8.5% of children (Zhang et al., N Engl J Med 2015). The share of carriers by gene (Yap et al., JAMA Netw Open
  2022; Zhang 2015 for children) turns the gene likelihood ratios into an updated yield; PREMM5, a tumour result's
  germline fraction or TP53 in pediatric adrenocortical tumours (27 of 39) is used instead when it is higher.

  `python scripts/yield_calibration.py` checks it against published yields by cancer type (INTERCEPT; Tempus, Yap
  et al. 2022; children, Zhang et al. 2015) for a patient with one tumour and no family history, averaged over each
  cohort's ages (`results/yield_calibration.md`). Because the overall rates are inputs, it compares relative yields:
  a type's rate over its cohort's overall rate, against the model's yield over its starting rate.

<!-- numbers:yield-calibration -->
| cancer type | cohort | published % | published relative | model relative |
|---|---|---|---|---|
| ovarian | INTERCEPT | 20.6 | 1.55 | 2.23 |
| pancreatic | INTERCEPT | 15.9 | 1.20 | 1.00 |
| colorectal | INTERCEPT | 15.3 | 1.15 | 1.16 |
| lung | INTERCEPT | 14.7 | 1.11 | 0.99 |
| cholangiocarcinoma | INTERCEPT | 14.5 | 1.09 | 1.00 |
| bladder | INTERCEPT | 14.2 | 1.07 | 1.00 |
| prostate | INTERCEPT | 13.7 | 1.03 | 0.99 |
| endometrial | INTERCEPT | 13.3 | 1.00 | 1.19 |
| melanoma | INTERCEPT | 7.3 | 0.55 | 1.00 |
| ovarian | Tempus | 13.8 | 1.88 | 2.23 |
| breast | Tempus | 10.8 | 1.47 | 1.65 |
| bladder | Tempus | 6.6 | 0.91 | 1.00 |
| lung | Tempus | 5.8 | 0.80 | 0.99 |
| solid tumours outside the CNS | Zhang | 16.7 | 1.96 | 1.52 |
| CNS tumours | Zhang | 8.6 | 1.01 | 1.13 |
| leukaemia | Zhang | 4.4 | 0.52 | 0.72 |

Spearman correlation of the relative yields 0.69 over 16 groups; median fold error 1.15.
<!-- /numbers -->

  The order is mostly right, but cancers without carrier tables (melanoma, bladder, lung) stay at the starting
  rate, so the model cannot say that a melanoma patient is less likely than average to carry a variant. Ovarian
  cancer is overstated (BRCA1/2 likelihood ratios from high-risk cohorts), and children's solid tumours are
  understated (only TP53 has a table). So the yield is shown as a ratio, and thresholds on the rate (the referral
  table's "expected yield >= 20%") inherit these errors.

The two ranking weights (tumour and age 4, pedigree 8, in log-likelihood units; `WEIGHTS` in `onco/engine.py`) were
chosen on the dev half of the parent repo's case-report notes, by syndrome-family mean reciprocal rank
(`results/notes_tuning.md`):

```
python -m onco notes                       # dev half of data/cancer_sets -> results/notes_dev.md
python -m onco notes --tune tumour_age pedigree
```

On those 775 syndrome notes (dev), against the same engine without this evidence:

| | syndrome family Top-1 | Top-3 | Top-10 |
|---|---|---|---|
| all syndromes | 47.4 → 48.6 | 68.4 → 70.5 | 82.1 → 83.9 |
| Lynch (46 notes) | 7 → 30 | 26 → 59 | |
| HBOC (43) | 12 → 23 | 42 → 51 | |
| Li-Fraumeni (28) | 32 → 36 | 50 → 57 | |

Some other syndromes lose (Cowden family Top-1 51 → 43, CMMRD 44 → 33): their patients' breast or colon cancers
now pull towards HBOC and Lynch. The expected yield separates syndrome from other tumour notes better than the
probability share (AUC 0.67 against 0.62), and PREMM5 separates Lynch-family notes with an AUC of 0.83. These are
dev numbers; the one-time tests on new papers and on the TP53 database are under Evaluation runs. The held-out
Phenopacket Store results below are unchanged: those patients have no ages or families.

## Evaluation runs

Each run answers one question. All of them remove a patient's own papers from the knowledge base before scoring.

| run | question | data | tuned on it? |
|---|---|---|---|
| `python -m onco evaluate` | ranking, referral and gene panel on published patients; referral of 500 published patients without cancer | Phenopacket Store, held-out diseases | no (the tier 2 threshold was set on the dev notes) |
| `python -m onco notes` | ranking and referral from free-text case reports, with and without the tumour-age and pedigree evidence | `data/cancer_sets`, dev half | the evidence weights |
| `python -m onco notes --half fresh` | the same on papers never used before, once | `data/cancer_sets/*_fresh.jsonl` | no: one-time test |
| `python -m onco notes --half fresh2` | the same on a second set of unused papers, for changes made after the first fresh run | `data/cancer_sets/*_fresh2.jsonl` | no: one-time test |
| `python -m onco tp53 <csv>` | Li-Fraumeni from tumours, ages and relatives; Chompret; expected yield | NCI TP53 database, test families | the ranker's family weight (dev families) |
| `python -m onco demo` | the six reviewed cases, read by a person | Phenopacket Store | no |
| `python eval_tumour_rules.py notes` | how often the parent repo's tumour testing rules fire | `data/cancer_sets`, dev half | no |
| `python scripts/adversarial_onco.py`, `scripts/nli_onco.py` | whether explanations survive misleading findings | Phenopacket Store | no |
| `python scripts/llm_referral_onco.py --half dev` | baseline: does a language model alone, given the same masked note, refer as well? | `data/cancer_sets`, any set | no (the model is not tuned) |
| `python scripts/referral_vs_llm_onco.py [dev]` | the referral tiers against the language model at every threshold (AUC, matched specificity), false referrals by rule group, cue split | saved results of the two runs above | no |
| `python scripts/eval_images_multicare.py run` (`scripts/sol_images_multicare.sbatch`) | image kind check, findings against the authors' captions (one description and 2-of-3 consensus) and the syndrome's rank with and without images | MultiCaRe figures of CPS case reports, dev half | no |
| `python -m onco numbers --readme onco/README.md` | every number quoted here and in the paper, from the saved results | `results/` | nothing is scored |
| `python -m onco review --data <folder with the fresh notes>` | review analyses: ROC/AUC and matched-specificity comparison with the language model, rules behind false referrals, Li-Fraumeni/Lynch/HBOC rank in the other tumour reports, the language model's input, the relative screen, notes for hand annotation | `results/review.md`, `review.json`, `review_fresh_cases.csv`, `reader_annotation.csv` | rescored with the current code; the recorded fresh numbers are unchanged |

A fresh notes set is built once from the raw datasets, leaving out every paper already in `*_selected.jsonl`:

```
python eval_cancer_sets.py filter pmc PMC-Patients-V2.json --fresh --seed 11
python eval_cancer_sets.py filter multicare <MultiCaRe folder> --fresh --seed 11
python -m onco notes --half fresh          # writes results/notes_fresh_started.json; a second run needs --again
```

Changes made after a fresh run (the NF1 text cues and Gorlin criteria, anything new) need a new set. It leaves out
the papers of every earlier fresh set too, and refuses to overwrite one:

```
python eval_cancer_sets.py filter pmc PMC-Patients-V2.json --fresh --tag fresh2 --seed 13
python eval_cancer_sets.py filter multicare <MultiCaRe folder> --fresh --tag fresh2 --seed 13
python -m onco notes --half fresh2         # writes results/notes_fresh2_started.json
```

Many case reports of a syndrome were written after the diagnosis: besides the masked syndrome name they may carry an
abbreviation or eponym (TSC, BHD, Birt-Hogg-Dubé with en dashes, Gorlin-Goltz), inheritance wording or a genetic test
result. Masking now hides the abbreviations and eponyms too, and `hoofbeats/cancer_sets.cues` records what is left per
note. The rules reader takes no findings from these words, but such notes describe a known diagnosis more fully, so
the notes report gives referral for notes with and without a cue; the no-cue row is the better estimate for an
undiagnosed patient. For a run made before this, `python scripts/cue_subset.py results/notes_fresh_cases.csv
data/cancer_sets/pmc_fresh.jsonl data/cancer_sets/multicare_fresh.jsonl` splits the saved results without scoring
again (fresh set: tier-1 sensitivity 41.3% without a cue, 62.1% with one, 50.5% overall).

The notes report also adds the referral signals one at a time: the published tumour testing guidelines, tumour
results and family history rules first, then this repo's whole-patient criteria, diagnostic criteria and PREMM5, then
tier 2, with 95% intervals over syndromes (sensitivity) and papers (specificity) and the mean over syndromes.
`python -m onco ablation results/notes_fresh_cases.csv` builds the same table from saved results (fresh set: the
published rules alone refer 22.4% at 95.1% specificity; tier 1 refers 50.5% at 90.5%).

The language-model baseline (`scripts/llm_referral_onco.py`; on Sol, `sbatch scripts/sol_llm_referral_onco.sbatch`
or `ARGS="--half fresh" sbatch ...`) asks the model whether to refer and for the chance of a germline finding, and
compares it with tiers 1 and 2 on the same notes, overall and for syndrome notes without a cue. Sentences holding a
masked name are dropped by default (`--masked keep` keeps them): "[masked] syndrome" would tell the model what the
rules reader ignores, and other tumour notes almost never have one. The model may have read these published reports
in training, which favours it.

`python scripts/referral_vs_llm_onco.py` (and `... dev`) compares the two at every operating point on the saved
replies (`results/referral_vs_llm_fresh.md`): read at a threshold on its own probability, the model matches tier 1
closely (48.0% sensitivity at 92.2% specificity against 50.5% at 90.5% on fresh), so the specificity gap at its own
yes/no is mostly a choice of operating point. Ranked over all reports, the tiers separate syndrome from other tumour
reports better (AUC 0.729 against 0.678; difference +0.051, paired bootstrap 95% interval +0.013 to +0.088; dev
+0.030, -0.001 to +0.062), and better still with ties within a tier broken by the syndrome share (0.749; +0.071,
+0.034 to +0.107; dev +0.041, +0.010 to +0.073). The same file breaks down which rule groups flag the other tumour reports (fresh: 154 of
1,195, of which 54 by whole-patient criteria alone, 58 by tumour-testing guidelines, 41 by the syndrome share alone)
and sensitivity with and without a cue left after masking (41.3% and 62.1%; 44% of syndrome notes have a cue, 1.5%
of the others).

### One-time results (2026-12-08)

**Fresh notes**: 392 syndrome notes and 1,195 other tumour notes from 1,587 papers (PMC-Patients and MultiCaRe)
that were never used before, run once with the weights, thresholds and criteria fixed on dev.

<!-- numbers:onetime -->
|  | dev | fresh |
|---|---|---|
| syndrome / other tumour notes | 775 / 577 | 392 / 1195 |
| tier 1 (refer): sensitivity / specificity % | 58.6 / 89.9 | 50.5 / 90.5 |
| tiers 1 and 2: sensitivity / specificity % | 64.4 / 85.4 | 57.7 / 87.1 |
| tier 1 sensitivity, notes without / with a cue % | 53.7 / 62.6 | 41.3 / 62.1 |
| earlier share flag (superseded): sensitivity / specificity % | 73.2 / 33.6 | 76.5 / 35.5 |
| AUC: probability share / expected yield / PREMM5 | 0.62 / 0.67 / 0.84 | 0.65 / 0.68 / 0.90 |
| family Top-1 / Top-3 %, without → with the tumour-age and pedigree evidence | 47.0 → 48.4 / 68.4 → 70.6 | 61.0 → 64.5 / 74.5 → 77.3 |
| Li-Fraumeni, Lynch and HBOC notes: family Top-1 % | 14.5 → 29.1 (n = 117) | 13.8 → 58.6 (n = 29) |
| language model alone: sensitivity / specificity % | 59.6 / 84.2 | 53.1 / 83.3 |
<!-- /numbers -->

The table is generated by `python -m onco numbers --readme onco/README.md` from `results/notes_<half>_cases.csv`
(`results/numbers.md` lists every number with its file). The dev column is the current system; each fresh column
is the system as it was on the day of that run (`results/notes_<half>_started.json`), so the fresh column does not
include the NF1 text cues or the Gorlin, Carney complex, A-T, DC, HDGC and juvenile polyposis criteria, which were
added afterwards on dev (on dev, tier 1 sensitivity was 53.9% on the day of the fresh run, 55.7% with the NF1 and Gorlin changes, and
58.6% with the five newer criteria, at the same specificity; Carney
complex 3 → 13 of 20 notes, A-T 8 → 13 of 23, HDGC 5 → 8 of 11, juvenile polyposis 8 → 9 of 13, DC 4 → 5 of 12,
since most DC notes lack the marrow failure the criteria require). Only a new fresh set can test them. The fresh cue split comes from
`scripts/cue_subset.py`, which saves `notes_fresh_cues.csv` next to the results.

Referral held on new papers. The ranking numbers are higher on fresh because half its syndrome notes are NF1 or
tuberous sclerosis (192 of 392), which rank well; compare with and without the evidence, not dev with fresh. The
Li-Fraumeni, Lynch and HBOC subset is small on fresh (29 notes, 24 of them Lynch). Weak on fresh: NF1 referral 45%
(dev 59%), Gorlin referral 37%, xeroderma pigmentosum Top-10 27%, FAP family Top-1 12%.

**TP53 database, test families**: 890 carriers with a tumour in the held-out families (release R21). These families
were used twice before, to test the ranker's family weight; the tumour-age and pedigree evidence was not tuned on
them. Li-Fraumeni family rank, without → with the evidence:

<!-- numbers:tp53 -->
| carriers | n | Top-1 % | Top-3 % | Top-10 % | referred % | Chompret met % |
|---|---|---|---|---|---|---|
| all carriers | 890 | 16.0 → 26.0 | 25.4 → 41.0 | 81.1 → 86.2 | 66.0 | 25.1 |
| probands | 628 | 17.8 → 25.3 | 24.5 → 37.9 | 79.6 → 82.5 | 64.3 | 22.3 |
| one tumour | 604 | 16.7 → 22.8 | 24.3 → 36.6 | 81.3 → 86.6 | 60.3 | 21.9 |
| two or more tumours | 286 | 14.3 → 32.5 | 27.6 → 50.3 | 80.8 → 85.3 | 78.0 | 31.8 |
| first tumour before 18 | 301 | 36.5 → 46.2 | 50.5 → 65.1 | 79.7 → 85.7 | 74.8 | 38.2 |
| with relatives' cancers | 426 | 17.1 → 35.9 | 30.8 → 59.4 | 86.4 → 94.1 | 73.9 | 52.3 |
<!-- /numbers -->

Tumour and age alone and pedigree alone each give about half of the gain (all carriers, Top-3 33.1 and 35.5). The
median expected yield is 20% (44% for carriers whose first tumour was before 18); among the fresh other tumour notes
8.7% reach 20%. Every carrier here has the syndrome, so this measures sensitivity only.

## Layout

| file | what it does |
|---|---|
| `onco/kb.py` | HPO ontology, annotations and n/m frequency shrinkage |
| `onco/ranker.py` | likelihood-ratio ranker, evidence lines, next findings |
| `onco/similar.py` | disease-profile and published-patient similarity (simGIC) |
| `onco/cps.py` | CPS definition, syndrome families, referral flag, gene panel, tumour annotations |
| `onco/family.py` | relatives from family history, kinship weights, Chompret, Amsterdam II-style and NCCN-style criteria |
| `onco/markers.py` | tumour results in notes (MMR, SDHB, SMARCB1/SMARCA4, DICER1) |
| `onco/predisposition.py` | whole-patient criteria, relatives from notes, PREMM5, tumour-age and pedigree evidence, expected yield |
| `onco/age_risk.tsv`, `onco/population_cancers.tsv`, `scripts/build_age_risk.py` | carrier risks by age and SEER, with sources |
| `onco/notes.py` | the parent repo's case-report notes (dev half or a fresh set), weight tuning, referral table |
| `onco/tp53.py` | NCI TP53 database carriers with and without the tumour-age and pedigree evidence |
| `onco/tumour_markers.tsv` | germline fraction by tumour result and tumour type, with sources |
| `onco/engine.py` | the two rankers, the combined score and the assessment report |
| `onco/images.py` | image sections, their prompts and checklists, prior-scan comparison, reliability |
| `onco/followup.py` | germline and tumour results, disease statuses, next steps |
| `scripts/eval_images_multicare.py`, `scripts/sol_images_multicare.sbatch` | image evaluation on MultiCaRe cancer case reports (download on a login node, run on a GPU node) |
| `scripts/sol_image_consensus.sbatch` | one-figure check of the kind check, consensus and body-part filter with a local vision model |
| `streamlit_app.py`, `onco/ui.py` | the web app and its input helpers |
| `onco/evaluate.py` | held-out oncology evaluation with disease-level bootstrap intervals |
| `configs/split.json` | dev diseases from the parent repo's frozen split; every other disease is held out |
| `configs/demo_cases.json` | the six reviewed cases and their reviewer notes |

Settings are carried over from the parent repo and were chosen there:

- **Ranker:** absent findings at half weight, and only for features the disease shows at least 80% of the time; n/m
  frequencies shrunk with a (2, 0.5) prior; likelihood-ratio floor 0.05.
- **Combined ranking:** a (8, 0.2) prior, partial-match weight 0.25, floor 0.2, and profile and patient weights of
  48 each.
- **Gene results:** a reported gene adds log(1e10) to its diseases in the combined ranking, and log(100) to them in
  the ranker.

## CPS definition

A disease counts as a CPS when it has an HPO neoplasm annotation and either a gene from a hand list of about 150
predisposition genes (`CPS_GENES`) or a cancer word in its name. Every Fanconi anemia group counts too. That gives
304 OMIM diseases. Check this list against ClinGen hereditary cancer curation before relying on it.

## Results (HPO 2026-09-01, Phenopacket Store 0.1.27)

The test set is published patients from diseases never used for tuning, at most 10 per disease. The table gives the
percentage with the correct syndrome in the Top-1 / Top-10 (CPS, tumour reported: 42 patients, 10 diseases; no
tumour yet: 23 / 7; other tumour patients: 126 / 52). Full intervals are in `results/evaluation.md`.

<!-- numbers:heldout -->
| method | CPS, tumour reported | CPS, no tumour yet | other tumour patients |
|---|---|---|---|
| ranker | 52.4 / 66.7 | 26.1 / 52.2 | 18.3 / 23.8 |
| combined | 26.2 / 66.7 | 34.8 / 47.8 | 21.4 / 28.6 |
| combined, rank among CPS only | 52.4 / 69.0 | 34.8 / 78.3 | – |
| combined, rank among syndrome families | 61.9 / 71.4 | 87.0 / 95.7 | – |
| ranker + gene | 59.5 / 69.0 | 39.1 / 78.3 | 23.0 / 32.5 |
| combined + gene | 57.1 / 76.2 | 56.5 / 91.3 | 33.3 / 75.4 |
<!-- /numbers -->

<!-- numbers:heldout-referral -->
| held-out measure | value |
|---|---|
| referral, tier 1 (a criterion): sensitivity, CPS patients | 38.5% (8.3 to 65.8) |
| referral, tier 1: specificity, other tumour patients | 96.0% (86.8 to 100.0) |
| referral, tiers 1 and 2: sensitivity, CPS patients | 58.5% (33.3 to 82.5) |
| referral, tiers 1 and 2: specificity, other tumour patients | 95.2% (85.7 to 100.0) |
| published patients without cancer referred (control) | 0.2% (1 of 500) |
| causal gene among suggested genes, top 10 only | 69.2% |
| causal gene among suggested genes, with syndrome families | 76.9% (dev 93.7%) |
<!-- /numbers -->

These patients come with findings only, so the family, tumour-result and note-based criteria cannot fire; the
case-report notes above test them. The control is a seeded sample of 500 published patients whose disease is not a
CPS and who have no tumour (they have no ages either, so the childhood checklist cannot fire).

Three findings shape how to read this:

- **The combined ranking loses to the plain ranker at Top-1 for held-out CPS patients who present with a tumour,
  and one disease explains it.** The ten metachondromatosis patients carry the same two findings (multiple
  enchondromatosis, multiple exostoses). The ranker puts metachondromatosis first; the combined ranking puts
  "Exostoses, multiple, type III" first, a disease annotated with the single term "multiple exostoses", whose
  profile similarity is high whenever that term matches. It is not a CPS, so ranking among syndromes or syndrome
  families skips it, which is why those rows do not show the drop. Without that disease the two are close, and on
  dev the combined ranking is ahead:

<!-- numbers:ranking-drop -->
| held-out CPS, tumour reported: Top-1 % | ranker | combined |
|---|---|---|
| all patients | 52.4 | 26.2 |
| each disease counted once | 50.9 | 38.9 |
| without Metachondromatosis (10 patients) | 37.5 | 34.4 |
| dev, all patients | 14.6 | 39.6 |
<!-- /numbers -->

  `results/evaluation.md` lists, for each group, the diseases where the two rankings differ and what the combined
  ranking puts first. Scaling a disease's profile score by n / (n + k) for n annotations fixes this case, but on
  dev it changes little (`python scripts/profile_shrink.py`, `results/profile_shrink.md`: k = 1 moves dev note
  family Top-3 from 70.5 to 72.1 and the Phenopacket dev groups by one patient). It was chosen after the held-out
  result was seen, so it is not switched on (`PROFILE_SHRINK = 0` in `onco/engine.py`); a fresh set would have to
  test it. The report shows both lists.
- **Ranks among syndromes count only the 304 CPS, and syndrome-family ranks only their 218 families** (190 of them a
  single entry), not all 8,465 diseases. A random order of the families would put the right one in the top 10 for
  4.6% of patients; the full-ranking rows are the comparison with other tools.
- **Ranking by syndrome family counts any entry of the family as a hit.** Families here come from the disease
  name, so they are broad: all Fanconi anemia groups are one family, which explains most of the jump for CPS
  patients without a tumour. Three TP53 entries (pediatric adrenocortical carcinoma, choroid plexus papilloma,
  glioma susceptibility 1) count as Li-Fraumeni.
- **Grouping genes by syndrome family was adopted on dev** (+25 points coverage for one more gene at the median).
  The held-out gain is +8.
- **A cancer-clinic prior on CPS was tested in the parent repo and not adopted.** Raising their prior odds by 27
  barely changed held-out results.

## Limits

- **Published case reports are not clinic patients.** Case reports are richer and more typical than a referral,
  and Phenopacket Store has no family history, so the held-out results here do not use it.
- **Family criteria are approximations.** Generations are not checked, and their false-flag rate has not been
  measured. A note's relatives are read with degree, side and age where it says them; otherwise its family findings
  count as one relative of unknown degree. A relative's unknown age is taken as 50 in the pedigree evidence.
- **Carrier risk tables cover Li-Fraumeni, Lynch and BRCA1/2 only**, from cohorts with few carriers at some ages
  (MSH6, PMS2); where a cohort saw no excess the ratio is 1. Male breast cancer and BRCA-related pancreatic and
  prostate cancer are not in them yet. The expected yield is checked only against published yields by cancer type
  (above), not calibrated on clinic patients or by family history.
- **Some syndromes are known only from one paper.** For those, leakage control leaves the system blind (demo case
  6, SMAD4 juvenile polyposis-HHT).
- **Small numbers.** Only 17 CPS diseases have held-out patients, so the intervals are wide.
- **Image evaluation is small.** MultiCaRe, Qwen2.5-VL-7B, 2-of-3 consensus, settings fixed on the dev half
  (2026-12-10) and then run once on the locked test half; both halves run on the final code on 2026-12-11 (dev: 67
  cases, 107 image groups, `results/images_multicare/report.md`; test: 79 cases, 126 groups,
  `results/images_multicare_test/report.md`). The kind check accepted 85% (dev) and 83% (test) of images in their
  labelled section. With image findings the syndrome was in the top 10 for 68.7% of dev cases (67.2% from the text
  alone) and 72.2% of test cases (70.9%; 95% CI 61 to 82%); over all 146 cases, 70.5% against 69.2%, and first for
  43.8% against 42.5% (images moved the syndrome up in 11 cases and down in 5): a small gain, the same on both
  halves, within the noise of these numbers. The dev run of 2026-12-10, on earlier code with sampled descriptions,
  gave 70.1% top 10 and a lower top 1 (38.8%). Precision against the captions is low and consensus did not reliably raise it:
  pathology 86% (18 of 21) with one description against 67% (4 of 6) with consensus on dev, 71% (5 of 7) against
  50% (2 of 4) on test; scan findings matched 4% of the time on test. Captions name only what the authors wanted to show, so
  precision is a lower bound, but the per-section numbers are too small to support a claim. Section reliabilities
  are not changed; endoscopy and eye have too few groups to judge.
- **Not a variant tool.** LIRICAL and Exomiser rank from phenotype plus a VCF. Here a gene result is just a reported
  gene symbol.

## Data and licence

HPO (hpo.jax.org) and Phenopacket Store (monarch-initiative) are downloaded by `download` and are not included. GPL-3.0,
as in the parent repo.
