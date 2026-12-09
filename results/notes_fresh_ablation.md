# Referral ablation (notes_fresh_cases.csv)

## Referral, one signal at a time

Cumulative. Sensitivity on syndrome notes (95% bootstrap over syndromes), its mean over syndromes (each syndrome counted once), and specificity on other tumour notes (95% bootstrap over papers).

| signals | sensitivity % (95% CI) | mean over syndromes % | specificity % (95% CI) |
|---|---|---|---|
| tumour testing guidelines (tumour type and age alone; Revised Bethesda) | 17.6 (8.4 to 36.8) | 31.2 | 95.1 (93.9 to 96.3) |
| + tumour results (MMR deficiency, SDHB, SMARCB1/SMARCA4 loss, DICER1) | 18.9 (8.7 to 39.6) | 32.0 | 95.1 (93.9 to 96.3) |
| + family history criteria = published guideline rules | 22.4 (11.8 to 43.2) | 35.5 | 95.1 (93.8 to 96.2) |
| + whole-patient criteria and PREMM5 = tier 1 | 50.5 (37.7 to 64.7) | 56.3 | 90.5 (88.8 to 92.2) |
| + tier 2: 85% or more of the probability on syndromes | 57.7 (47.0 to 69.6) | 62.6 | 87.1 (85.1 to 89.0) |
| reference: probability share on syndromes >= 1.4% | 76.5 (71.0 to 81.6) | 74.9 | 35.5 (32.8 to 38.2) |
