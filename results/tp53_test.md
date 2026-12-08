# NCI TP53 database carriers (test families)

Every carrier with a tumour, from their tumours, ages and relatives' cancers. Li-Fraumeni counts as found when its syndrome family (the Li-Fraumeni entry and the TP53 tumour entries) is ranked first / in the top 3 / top 10. The family weight in the ranker was tuned on the dev families in the parent repo and tested once on the test families; the tumour-age and pedigree evidence was tuned on case-report notes, not on this database.

| carriers | n | without the evidence: Top-1 / 3 / 10 % | tumour and age only: Top-1 / 3 / 10 % | pedigree only: Top-1 / 3 / 10 % | both (current weights): Top-1 / 3 / 10 % |
|---|---|---|---|---|---|
| all carriers | 890 | 16.0 / 25.4 / 81.1 | 20.8 / 33.1 / 84.5 | 21.6 / 35.5 / 83.6 | 26.0 / 41.0 / 86.2 |
| probands | 628 | 17.8 / 24.5 / 79.6 | 22.5 / 32.2 / 82.0 | 20.7 / 31.7 / 80.6 | 25.3 / 37.9 / 82.5 |
| one tumour | 604 | 16.7 / 24.3 / 81.3 | 18.7 / 28.3 / 84.6 | 21.5 / 33.9 / 83.9 | 22.8 / 36.6 / 86.6 |
| two or more tumours | 286 | 14.3 / 27.6 / 80.8 | 25.2 / 43.4 / 84.3 | 21.7 / 38.8 / 82.9 | 32.5 / 50.3 / 85.3 |
| first tumour before 18 | 301 | 36.5 / 50.5 / 79.7 | 40.5 / 57.8 / 83.7 | 43.2 / 58.5 / 83.1 | 46.2 / 65.1 / 85.7 |
| with relatives' cancers | 426 | 17.1 / 30.8 / 86.4 | 25.1 / 43.0 / 90.6 | 28.9 / 51.9 / 91.5 | 35.9 / 59.4 / 94.1 |

## Referral

| carriers | n | Chompret met % | whole-patient criteria % | referred % | median expected yield % | yield >= 20% % |
|---|---|---|---|---|---|---|
| all carriers | 890 | 25.1 | 21.6 | 66.0 | 20 | 49.9 |
| probands | 628 | 22.3 | 21.8 | 64.3 | 18 | 45.5 |
| one tumour | 604 | 21.9 | 21.0 | 60.3 | 18 | 45.0 |
| two or more tumours | 286 | 31.8 | 22.7 | 78.0 | 24 | 60.1 |
| first tumour before 18 | 301 | 38.2 | 61.5 | 74.8 | 44 | 70.4 |
| with relatives' cancers | 426 | 52.3 | 22.3 | 73.9 | 30 | 73.7 |
