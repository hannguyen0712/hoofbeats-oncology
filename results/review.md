# Analyses for the review (2026-12-12)

From the saved fresh results (notes_fresh_cases.csv and the language model's replies), plus one rescoring pass with the current code (review_fresh_cases.csv) for rule names, the target families in the other tumour reports, the language model's input and the relative screen. The recorded fresh numbers are unchanged.

## System against the language model across operating points

|  | value |
|---|---|
| AUC, system (criterion first, then syndrome share) | 0.749 |
| AUC, language model probability | 0.678 |
| AUC difference, 95% CI | +0.071 (+0.010 to +0.142) |
| partial AUC above 80% specificity, system / model | 0.470 / 0.429 |
| tier 1: sensitivity at 90.5% specificity | 50.5 |
| model at the same specificity | 48.9 (difference +1.6, -10.4 to +16.0) |
| tiers 1 and 2: sensitivity at 87.1% specificity | 57.7 |
| model at the same specificity | 50.9 |
| model yes/no: sensitivity at 83.3% specificity | 53.1 |
| system at the same specificity | 59.7 (difference +6.6, -1.5 to +17.2) |
| distinct probability values the model used | 13 |

Sensitivity at a fixed specificity is read from each ROC curve, interpolated between its points. Intervals: paired bootstrap, resampling syndromes and papers.

## False referrals in the other tumour reports (recorded run)

113 of 1195 other tumour reports met a criterion and 41 more reached tier 2.

| rule group | met | the only group met |
|---|---|---|
| tumour_rules | 58 | 41 |
| markers | 0 | 0 |
| family_rules | 3 | 1 |
| patient_rules | 69 | 54 |

## Rules behind false referrals (current code)

| rule | other tumour reports |
|---|---|
| PREMM5 2.5% or more (Lynch) | 55 |
| Breast carcinoma before 51 | 17 |
| Paraganglioma at any age | 11 |
| Chompret (Li-Fraumeni) | 10 |
| Childhood: features of a predisposition syndrome | 10 |
| Pheochromocytoma at any age | 6 |
| Childhood: tumour type that suggests a predisposition | 6 |
| Breast carcinoma in a male | 4 |
| Retinoblastoma at any age | 4 |
| Revised Bethesda: colorectal and another Lynch cancer | 3 |
| Colorectal cancer before 50 | 3 |
| Adrenocortical carcinoma at any age | 3 |

## Tumour-age and pedigree terms in the other tumour reports (current code)

These terms change the ranking only; the referral tier does not use them.

| family | first with / without | top 3 with / without | into top 3 | out of top 3 |
|---|---|---|---|---|
| Li-Fraumeni | 44 / 25 | 100 / 54 | 51 | 5 |
| Lynch | 10 / 5 | 37 / 16 | 22 | 1 |
| HBOC | 8 / 6 | 35 / 27 | 10 | 2 |

Any of the three first: 62 with the terms, 36 without.

## Current code and the language model's input (not held out)

|  | tier 1 sens / spec | tiers 1 and 2 sens / spec |
|---|---|---|
| current code | 55.1 / 90.4 | 60.7 / 86.9 |
| masked sentences dropped | 47.2 / 90.4 | 52.6 / 86.9 |

## Missed syndrome reports without a scorable relative

Of 132, a keyword screen (a sentence naming a relative and a tumour) found 2; 18 more deny a family history and 112 mention neither. All notes: reader and screen both 91, reader only 97, screen only 19, neither 1380. The screen over-counts (any relative and tumour word in one sentence); results/reader_annotation.csv holds notes for hand checking.

## TP53 carriers and the Chompret criteria (recorded run)

52.1% of 890 carriers have no relative with a recorded cancer and 14.8% no age at diagnosis. Chompret was met by 55.1% of carriers with both and 0.0% of those without a relative.
