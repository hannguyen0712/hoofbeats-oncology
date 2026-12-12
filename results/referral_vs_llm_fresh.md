# Referral against Qwen/Qwen2.5-7B-Instruct (fresh notes)

392 syndrome and 1195 other tumour reports; the model's reply gives a probability that testing finds a variant, read here at every threshold.

| | sensitivity | specificity |
|---|---|---|
| Refer (tier 1) | 50.5 | 90.5 |
| Refer or Consider | 57.7 | 87.1 |
| model's own yes/no | 53.1 | 83.3 |
| model probability > 0.00 | 94.1 | 6.1 |
| model probability > 0.05 | 76.8 | 30.1 |
| model probability > 0.10 | 53.1 | 83.3 |
| model probability > 0.20 | 48.0 | 92.2 |
| model probability > 0.25 | 46.7 | 92.8 |
| model probability > 0.30 | 45.9 | 93.0 |
| model probability > 0.40 | 45.7 | 93.0 |
| model probability > 0.60 | 44.1 | 93.3 |
| model probability > 0.70 | 17.3 | 98.7 |
| model probability > 0.80 | 4.6 | 99.9 |
| model probability > 0.85 | 4.1 | 100.0 |
| model probability > 0.90 | 0.3 | 100.0 |

AUC: tiers 0.729, model probability 0.678; difference +0.051 (paired bootstrap 95% interval +0.013 to +0.088, 2,000 resamples of reports). The model's probability takes few distinct values, so its curve has few points.

Tiers with ties broken by the syndrome share: AUC 0.749; difference +0.071 (+0.034 to +0.107).

## What flags the other tumour reports (Refer or Consider)

154 of 1195 flagged.

| rule group | reports |
|---|---|
| tumour-testing guidelines | 58 |
| tumour test results | 0 |
| family-history criteria | 3 |
| whole-patient criteria | 69 |
| whole-patient criteria alone | 54 |
| syndrome share alone (Consider) | 41 |

## A cue left after masking

A cue is a syndrome abbreviation, inheritance wording or a test result the masking does not remove.

| | notes with a cue | Refer sensitivity, no cue | Refer sensitivity, cue |
|---|---|---|---|
| syndrome reports | 44.4% | 41.3 | 62.1 |
| other tumour reports | 1.5% | | |
