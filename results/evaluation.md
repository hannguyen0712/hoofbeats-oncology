# Oncology evaluation (2026-12-12)

304 cancer predisposition syndromes (CPS). Up to 10 published patients per disease and group; dev = diseases on the dev side of configs/split.json, held = the rest. Each patient's own papers are removed from the knowledge base before scoring. Referral: tier 1, a published criterion (family history, tumour result, tumour testing guideline, whole-patient); tier 2, no criterion but 85% or more of the probability on syndromes. Patients come with findings only (no notes, relatives or tumour results). The earlier share flag (threshold for 90% dev sensitivity: 0.014; shipped: 0.014) is superseded by the tiers and kept only for comparison. Intervals: 95% bootstrap over diseases. Ranks among syndromes count only the 304 CPS, and ranks among syndrome families only their 218 families, not all 8465 diseases: a random order of the families would put the right one in the top 10 for 4.6% of patients.

## dev, cps (63 patients, 7 diseases)

| method | Top-1 | Top-10 | MRR |
|---|---|---|---|
| ranker | 11.1 (1.4 to 25.4) | 38.1 (15.6 to 62.9) | 20.3 (6.6 to 38.1) |
| combined | 39.7 (15.8 to 64.7) | 66.7 (37.1 to 89.1) | 48.4 (23.6 to 72.3) |
| ranker + gene | 44.4 (23.1 to 63.2) | 63.5 (33.3 to 90.2) | 51.6 (27.3 to 73.2) |
| combined + gene | 90.5 (81.2 to 98.4) | 100.0 (100.0 to 100.0) | 95.0 (89.8 to 99.2) |
| combined, rank among syndromes only | 47.6 (21.0 to 73.5) | 82.5 (50.8 to 100.0) | 59.9 (32.3 to 81.2) |
| combined, rank among syndrome families | 82.5 (65.2 to 96.8) | 100.0 (100.0 to 100.0) | 90.9 (82.1 to 98.0) |
| ranker, rank among syndrome families | 42.9 (25.7 to 60.7) | 92.1 (79.4 to 100.0) | 62.7 (44.1 to 76.4) |

Ranker against combined at Top-1, diseases where they differ:

| disease | patients | distinct finding sets | ranker Top-1 % | combined Top-1 % | combined ranks first (most often) |
|---|---|---|---|---|---|
| Neurofibromatosis, type 1 | 10 | 6 | 50 | 100 | Neurofibromatosis, type 1 (CPS) |
| Noonan syndrome 1 | 10 | 10 | 0 | 30 | Cardiofaciocutaneous syndrome 1 (CPS) |
| Noonan syndrome 2 | 10 | 10 | 10 | 40 | Noonan syndrome 2 (CPS) |
| Immunodeficiency, common variable, 13 | 10 | 10 | 0 | 20 | Immunodeficiency 120 (CPS) |
| Ataxia-Pancytopenia syndrome | 9 | 9 | 11 | 67 | Ataxia-Pancytopenia syndrome (CPS) |

| Top-1 % | ranker | combined |
|---|---|---|
| each disease once | 10.2 | 36.7 |
| without Neurofibromatosis, type 1 (10 patients) | 3.8 | 28.3 |

## dev, cps + tumour (48 patients, 9 diseases)

| method | Top-1 | Top-10 | MRR |
|---|---|---|---|
| ranker | 14.6 (0.0 to 31.2) | 31.2 (4.8 to 62.2) | 21.2 (3.3 to 43.1) |
| combined | 39.6 (12.2 to 67.2) | 70.8 (43.5 to 92.3) | 48.8 (21.5 to 73.0) |
| ranker + gene | 25.0 (4.9 to 44.5) | 72.9 (36.4 to 94.9) | 39.7 (17.6 to 59.4) |
| combined + gene | 95.8 (88.2 to 100.0) | 100.0 (100.0 to 100.0) | 97.9 (94.1 to 100.0) |
| combined, rank among syndromes only | 45.8 (17.8 to 71.4) | 75.0 (47.1 to 97.0) | 57.2 (28.1 to 81.5) |
| combined, rank among syndrome families | 81.2 (64.9 to 95.7) | 97.9 (93.2 to 100.0) | 89.4 (79.8 to 97.8) |
| ranker, rank among syndrome families | 41.7 (14.9 to 71.4) | 85.4 (72.6 to 98.2) | 52.8 (27.2 to 77.8) |

Ranker against combined at Top-1, diseases where they differ:

| disease | patients | distinct finding sets | ranker Top-1 % | combined Top-1 % | combined ranks first (most often) |
|---|---|---|---|---|---|
| Ataxia-Pancytopenia syndrome | 10 | 10 | 10 | 50 | Ataxia-Pancytopenia syndrome (CPS) |
| Neurofibromatosis, type 1 | 10 | 10 | 40 | 90 | Neurofibromatosis, type 1 (CPS) |
| Rhabdoid tumor predisposition syndrome 1 | 10 | 4 | 0 | 10 | Rhabdoid tumor predisposition syndrome 2 (CPS) |
| Immunodeficiency, common variable, 13 | 6 | 6 | 0 | 17 | Leukemia, acute lymphocytic, susceptibility to, 1 (CPS) |
| Multiple endocrine neoplasia 1 | 1 | 1 | 0 | 100 | Multiple endocrine neoplasia 1 (CPS) |

| Top-1 % | ranker | combined |
|---|---|---|
| each disease once | 16.7 | 40.7 |
| without Ataxia-Pancytopenia syndrome (10 patients) | 15.8 | 36.8 |

## dev, other + tumour (17 patients, 14 diseases)

| method | Top-1 | Top-10 | MRR |
|---|---|---|---|
| ranker | 0.0 (0.0 to 0.0) | 17.6 (0.0 to 36.8) | 5.1 (0.3 to 10.4) |
| combined | 11.8 (0.0 to 27.8) | 11.8 (0.0 to 27.8) | 12.9 (0.7 to 28.6) |
| ranker + gene | 11.8 (0.0 to 27.8) | 29.4 (6.2 to 52.9) | 16.6 (3.3 to 32.2) |
| combined + gene | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) | 100.0 (100.0 to 100.0) |

## dev: referral and germline genes

| measure | value |
|---|---|
| referral, tier 1 (a criterion): sensitivity, CPS patients | 18.0 (1.9 to 41.4) |
| referral, tier 1 (a criterion): specificity, other tumour patients | 100.0 (100.0 to 100.0) |
| referral, tiers 1 and 2: sensitivity, CPS patients | 28.8 (12.9 to 51.0) |
| referral, tiers 1 and 2: specificity, other tumour patients | 100.0 (100.0 to 100.0) |
| earlier share flag (superseded): sensitivity, CPS patients | 90.1 (76.0 to 100.0) |
| earlier share flag (superseded): specificity, other tumour patients | 76.5 (50.0 to 100.0) |
| earlier share flag (superseded): AUC | 0.93 |
| causal gene in panel (top) | 68.5 (42.4 to 86.9) |
| median panel size (top) | 4 genes |
| causal gene in panel (families) | 93.7 (82.9 to 100.0) |
| median panel size (families) | 5 genes |

## held, cps (23 patients, 7 diseases)

| method | Top-1 | Top-10 | MRR |
|---|---|---|---|
| ranker | 26.1 (6.7 to 63.6) | 52.2 (21.7 to 95.5) | 35.0 (13.0 to 74.2) |
| combined | 34.8 (9.1 to 80.0) | 47.8 (15.4 to 95.5) | 39.9 (12.6 to 85.9) |
| ranker + gene | 39.1 (10.0 to 87.5) | 78.3 (44.4 to 100.0) | 53.4 (26.9 to 91.7) |
| combined + gene | 65.2 (23.8 to 100.0) | 100.0 (100.0 to 100.0) | 81.5 (59.8 to 100.0) |
| combined, rank among syndromes only | 34.8 (9.1 to 80.0) | 78.3 (44.4 to 100.0) | 45.7 (20.1 to 87.5) |
| combined, rank among syndrome families | 87.0 (66.7 to 100.0) | 95.7 (80.0 to 100.0) | 91.3 (75.1 to 100.0) |
| ranker, rank among syndrome families | 65.2 (41.2 to 95.5) | 95.7 (80.0 to 100.0) | 79.0 (63.6 to 96.2) |

Ranker against combined at Top-1, diseases where they differ:

| disease | patients | distinct finding sets | ranker Top-1 % | combined Top-1 % | combined ranks first (most often) |
|---|---|---|---|---|---|
| Fanconi anemia, complementation group C | 4 | 4 | 25 | 50 | Fanconi anemia, complementation group C (CPS) |
| Immunodeficiency 120 | 3 | 3 | 67 | 100 | Immunodeficiency 120 (CPS) |

| Top-1 % | ranker | combined |
|---|---|---|
| each disease once | 41.7 | 50.0 |
| without Noonan syndrome 3 (7 patients) | 37.5 | 50.0 |

## held, cps + tumour (42 patients, 10 diseases)

| method | Top-1 | Top-10 | MRR |
|---|---|---|---|
| ranker | 52.4 (13.2 to 86.7) | 66.7 (29.4 to 95.9) | 57.9 (21.5 to 89.0) |
| combined | 26.2 (2.5 to 65.7) | 66.7 (30.4 to 95.8) | 41.2 (14.4 to 70.9) |
| ranker + gene | 59.5 (23.7 to 89.7) | 69.0 (30.0 to 98.4) | 64.1 (27.1 to 93.0) |
| combined + gene | 66.7 (25.7 to 97.2) | 100.0 (100.0 to 100.0) | 75.6 (45.2 to 98.4) |
| combined, rank among syndromes only | 52.4 (12.0 to 88.9) | 69.0 (31.2 to 100.0) | 57.3 (20.3 to 90.8) |
| combined, rank among syndrome families | 61.9 (24.0 to 92.6) | 71.4 (33.3 to 100.0) | 66.2 (28.5 to 95.6) |
| ranker, rank among syndrome families | 69.0 (31.2 to 97.1) | 76.2 (38.4 to 100.0) | 71.5 (34.3 to 98.1) |

Ranker against combined at Top-1, diseases where they differ:

| disease | patients | distinct finding sets | ranker Top-1 % | combined Top-1 % | combined ranks first (most often) |
|---|---|---|---|---|---|
| Metachondromatosis | 10 | 1 | 100 | 0 | Exostoses, multiple, type III (not a CPS) |
| Tuberous sclerosis-1 | 5 | 5 | 20 | 0 | Tuberous sclerosis-2 (CPS) |

| Top-1 % | ranker | combined |
|---|---|---|
| each disease once | 50.9 | 38.9 |
| without Metachondromatosis (10 patients) | 37.5 | 34.4 |

## held, other + tumour (126 patients, 52 diseases)

| method | Top-1 | Top-10 | MRR |
|---|---|---|---|
| ranker | 18.3 (6.1 to 32.2) | 23.8 (11.3 to 38.2) | 20.7 (8.7 to 34.7) |
| combined | 21.4 (9.4 to 35.8) | 28.6 (13.9 to 45.2) | 23.9 (11.1 to 38.8) |
| ranker + gene | 23.0 (10.4 to 37.8) | 32.5 (17.4 to 48.8) | 25.5 (12.7 to 39.8) |
| combined + gene | 72.2 (52.7 to 89.6) | 98.4 (95.5 to 100.0) | 83.7 (73.2 to 93.1) |

## held: referral and germline genes

| measure | value |
|---|---|
| referral, tier 1 (a criterion): sensitivity, CPS patients | 38.5 (8.3 to 65.8) |
| referral, tier 1 (a criterion): specificity, other tumour patients | 96.0 (86.8 to 100.0) |
| referral, tiers 1 and 2: sensitivity, CPS patients | 58.5 (33.3 to 82.5) |
| referral, tiers 1 and 2: specificity, other tumour patients | 95.2 (85.7 to 100.0) |
| earlier share flag (superseded): sensitivity, CPS patients | 89.2 (78.6 to 100.0) |
| earlier share flag (superseded): specificity, other tumour patients | 60.3 (42.6 to 80.9) |
| earlier share flag (superseded): AUC | 0.86 |
| causal gene in panel (top) | 69.2 (42.8 to 92.0) |
| median panel size (top) | 4 genes |
| causal gene in panel (families) | 76.9 (50.0 to 97.4) |
| median panel size (families) | 4 genes |

## Control: published patients without cancer (500 patients, 259 diseases)

A seeded sample of patients whose disease is not a CPS and who have no tumour; the share referred is the false referral rate outside oncology. They have no ages, notes or relatives, so the childhood, family and note-based rules cannot fire.

| measure | referred |
|---|---|
| referral, tier 1 (a criterion) | 0.0 (0.0 to 0.0) |
| referral, tiers 1 and 2 | 0.2 (0.0 to 0.6) |
