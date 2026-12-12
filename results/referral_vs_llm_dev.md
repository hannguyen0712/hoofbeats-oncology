# Referral against Qwen/Qwen2.5-7B-Instruct (dev notes)

775 syndrome and 577 other tumour reports; the model's reply gives a probability that testing finds a variant, read here at every threshold.

| | sensitivity | specificity |
|---|---|---|
| Refer (tier 1) | 58.6 | 89.9 |
| Refer or Consider | 64.4 | 85.4 |
| model's own yes/no | 59.6 | 84.2 |
| model probability > 0.00 | 95.9 | 7.1 |
| model probability > 0.05 | 83.7 | 30.8 |
| model probability > 0.10 | 59.6 | 84.2 |
| model probability > 0.20 | 52.5 | 90.3 |
| model probability > 0.25 | 50.6 | 91.5 |
| model probability > 0.30 | 48.3 | 91.5 |
| model probability > 0.40 | 48.1 | 91.5 |
| model probability > 0.60 | 45.8 | 91.5 |
| model probability > 0.70 | 15.5 | 99.0 |
| model probability > 0.80 | 3.2 | 99.7 |
| model probability > 0.85 | 2.8 | 99.7 |
| model probability > 0.90 | 0.1 | 99.8 |

AUC: tiers 0.759, model probability 0.729; difference +0.030 (paired bootstrap 95% interval -0.001 to +0.062, 2,000 resamples of reports). The model's probability takes few distinct values, so its curve has few points.

Tiers with ties broken by the syndrome share: AUC 0.770; difference +0.041 (+0.010 to +0.073).

## What flags the other tumour reports (Refer or Consider)

84 of 577 flagged.

| rule group | reports |
|---|---|
| tumour-testing guidelines | 28 |
| tumour test results | 0 |
| family-history criteria | 4 |
| whole-patient criteria | 34 |
| whole-patient criteria alone | 28 |
| syndrome share alone (Consider) | 26 |

## A cue left after masking

A cue is a syndrome abbreviation, inheritance wording or a test result the masking does not remove.

| | notes with a cue | Refer sensitivity, no cue | Refer sensitivity, cue |
|---|---|---|---|
| syndrome reports | 54.6% | 53.7 | 62.6 |
| other tumour reports | 2.1% | | |
