# Expected yield against published yields by cancer type

Each group is a patient with one tumour of that type and no family history, averaged over the cohort's ages (adults: normal, mean 61.4, SD 12.2, as in INTERCEPT; children: 1 to 19), over both sexes where the cancer is not sex-specific, and over the listed tumour types for children. The model starts from 13.3% for adults (INTERCEPT, odds x1.38 below 50) and 8.5% for children (Zhang), so absolute agreement with those two is partly built in; the test is the relative yield: a type's rate divided by its cohort's overall rate (INTERCEPT 13.3%, Tempus 7.3%, Zhang 8.5%), against the model's yield divided by its starting rate. INTERCEPT: Samadder et al., JAMA Oncol 2021: 397 of 2,984 adults; Tempus: Yap et al., JAMA Netw Open 2022: 2,534 of 34,642 patients; Zhang: Zhang et al., N Engl J Med 2015: 95 of 1,120 children.

| cancer type | cohort | published % | published relative | model % | model relative | model / published |
|---|---|---|---|---|---|---|
| ovarian | INTERCEPT | 20.6 | 1.55 | 31.2 | 2.23 | 1.44 |
| pancreatic | INTERCEPT | 15.9 | 1.20 | 14.0 | 1.00 | 0.84 |
| colorectal | INTERCEPT | 15.3 | 1.15 | 16.2 | 1.16 | 1.01 |
| lung | INTERCEPT | 14.7 | 1.11 | 13.9 | 0.99 | 0.90 |
| cholangiocarcinoma | INTERCEPT | 14.5 | 1.09 | 14.0 | 1.00 | 0.92 |
| bladder | INTERCEPT | 14.2 | 1.07 | 14.0 | 1.00 | 0.94 |
| prostate | INTERCEPT | 13.7 | 1.03 | 13.8 | 0.99 | 0.96 |
| endometrial | INTERCEPT | 13.3 | 1.00 | 16.6 | 1.19 | 1.19 |
| melanoma | INTERCEPT | 7.3 | 0.55 | 14.0 | 1.00 | 1.82 |
| ovarian | Tempus | 13.8 | 1.88 | 31.2 | 2.23 | 1.18 |
| breast | Tempus | 10.8 | 1.47 | 23.0 | 1.65 | 1.12 |
| bladder | Tempus | 6.6 | 0.91 | 14.0 | 1.00 | 1.10 |
| lung | Tempus | 5.8 | 0.80 | 13.9 | 0.99 | 1.25 |
| solid tumours outside the CNS | Zhang | 16.7 | 1.96 | 14.4 | 1.52 | 0.78 |
| CNS tumours | Zhang | 8.6 | 1.01 | 10.7 | 1.13 | 1.12 |
| leukaemia | Zhang | 4.4 | 0.52 | 6.8 | 0.72 | 1.39 |

Spearman correlation of the relative yields 0.60 over 16 groups. Median fold error 1.15: 1.18 for cancer types with carrier risk tables (BRCA1/2, Lynch, TP53), 1.10 for those without, which stay at the starting rate. Overstated by 1.3 times or more: ovarian (INTERCEPT, x1.44), melanoma (INTERCEPT, x1.82), leukaemia (Zhang, x1.39). Understated by 0.8 times or less: solid tumours outside the CNS (Zhang, x0.78). Read the yield as a relative score: how much more likely a variant is than in unselected patients with cancer.
