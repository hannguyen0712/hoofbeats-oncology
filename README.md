# hoofbeats-oncology

Phenotype-first screening for cancer predisposition syndromes (CPS). This is a lean fork of
hoofbeats for cancer genetics. It keeps the parts that matter for a patient's findings and gene results, and adds an
oncology layer on top.

For each patient it reports:

- **Referral flag.** The share of the ranker's probability that falls on CPS, compared with a threshold set on dev
  for 90% sensitivity (1.4%). Above the threshold, germline review is suggested.
- **Leading syndromes.** The top CPS, wherever they fall in the full differential, each with its genes and HPO
  tumour annotations, marked present or absent in the patient. These are annotations, not lifetime risks.
- **Germline genes to consider.** Genes of the CPS in the top 10, widened to every syndrome in the same family
  (all Fanconi anemia groups, TSC1 with TSC2, all MEN types, all hereditary paraganglioma types).
- **Combined ranking.** The LIRICAL-style ranker, plus how well the patient matches each disease profile, plus the
  most similar published patient.
- **Ranker probabilities.** Each disease's probability, with evidence lines that cite their papers.
- **Next findings.** The findings that would best separate the leading diagnoses.
- **After a gene result.** The re-ranked list, once the reported gene is added to the combined ranking.

Not for clinical use. This is a research tool built on open data.

## Setup

```
pip install -r requirements.txt
python -m onco download        # HPO hp.obo, phenotype.hpoa, genes_to_disease.txt, Phenopacket Store -> data/
```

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

`family_history`, `age` and `notes` are shown in the report but not scored. A Phenopacket is read as it is. When a
patient comes from a published paper, its references are removed from the knowledge base before scoring (leakage
control).

## Layout

| file | what it does |
|---|---|
| `onco/kb.py` | HPO ontology, annotations and n/m frequency shrinkage |
| `onco/ranker.py` | likelihood-ratio ranker, evidence lines, next findings |
| `onco/similar.py` | disease-profile and published-patient similarity (simGIC) |
| `onco/cps.py` | CPS definition, syndrome families, referral flag, gene panel, tumour annotations |
| `onco/engine.py` | the two rankers, the combined score and the assessment report |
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
percentage with the correct syndrome in the Top-1 / Top-10. Full intervals are in `results/evaluation.md`.

| method | CPS, tumour reported (42 / 10 diseases) | CPS, no tumour yet (23 / 7) | other tumour patients (126 / 52) |
|---|---|---|---|
| ranker | 52 / 67 | 26 / 52 | 18 / 24 |
| combined | 26 / 67 | 35 / 48 | 21 / 29 |
| combined, rank among CPS only | 52 / 69 | 35 / 78 | – |
| ranker + gene | 60 / 69 | 39 / 78 | 23 / 33 |
| combined + gene | 57 / 76 | 57 / 91 | 33 / 75 |

| held-out measure | value |
|---|---|
| referral flag, sensitivity (CPS patients) | 89% (79 to 100) |
| referral flag, specificity (other tumour patients) | 60% (43 to 81) |
| AUC | 0.86 |
| causal gene among suggested genes, top 10 only | 69%, median 4 genes |
| causal gene among suggested genes, with syndrome families | 77%, median 4 genes (dev: 69% → 94%, median 5) |

Three findings shape how to read this:

- **The combined ranking loses to the plain ranker at Top-1 for CPS patients who present with a tumour.** This
  reverses the all-disease result, so the report shows both lists.
- **Grouping genes by syndrome family was adopted on dev** (+25 points coverage for one more gene at the median).
  The held-out gain is +8.
- **A cancer-clinic prior on CPS was tested in the parent repo and not adopted.** Raising their prior odds by 27
  barely changed held-out results.

## Limits

- **Published case reports are not clinic patients.** Case reports are richer and more typical than a referral,
  and family history of cancer is not scored. MIPOGG and the Jongmans checklist rely heavily on family history.
- **Some syndromes are known only from one paper.** For those, leakage control leaves the system blind (demo case
  6, SMAD4 juvenile polyposis-HHT).
- **Small numbers.** Only 17 CPS diseases have held-out patients, so the intervals are wide.
- **Not a variant tool.** LIRICAL and Exomiser rank from phenotype plus a VCF. Here a gene result is just a reported
  gene symbol.

## Data and licence

HPO (hpo.jax.org) and Phenopacket Store (monarch-initiative) are downloaded by `download` and are not included. GPL-3.0,
as in the parent repo.
