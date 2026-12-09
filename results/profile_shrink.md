# Profile-size shrinkage of the combined ranking

The profile score of a disease with n annotations is scaled by n / (n + k). k = 0 is the shipped ranking (onco/engine.py PROFILE_SHRINK). Dev: 128 Phenopacket Store patients and 775 syndrome notes.

## Dev (chooses k)

| k | Phenopacket dev CPS, Top-1 / Top-10 | Phenopacket dev CPS + tumour | Phenopacket dev other + tumour | dev notes: family Top-1 / Top-3 | dev notes: Top-10 |
|---|---|---|---|---|---|
| 0.0 | 39.7 / 66.7 | 39.6 / 70.8 | 11.8 / 11.8 | 48.6 / 70.5 | 69.2 |
| 0.5 | 38.1 / 66.7 | 41.7 / 70.8 | 11.8 / 11.8 | 49.4 / 71.1 | 69.4 |
| 1.0 | 38.1 / 66.7 | 39.6 / 72.9 | 11.8 / 11.8 | 49.4 / 72.1 | 69.2 |
| 2.0 | 38.1 / 66.7 | 45.8 / 70.8 | 11.8 / 11.8 | 49.7 / 71.6 | 69.0 |
| 4.0 | 38.1 / 66.7 | 50.0 / 66.7 | 11.8 / 11.8 | 50.5 / 71.0 | 68.1 |

## Held-out Phenopacket Store (already seen; for information, not for choosing k)

| k | CPS, Top-1 / Top-10 | CPS + tumour | other + tumour |
|---|---|---|---|
| 0.0 | 34.8 / 47.8 | 26.2 / 66.7 | 21.4 / 28.6 |
| 0.5 | 34.8 / 47.8 | 50.0 / 66.7 | 21.4 / 28.6 |
| 1.0 | 34.8 / 47.8 | 50.0 / 66.7 | 21.4 / 28.6 |
| 2.0 | 34.8 / 47.8 | 50.0 / 66.7 | 21.4 / 28.6 |
| 4.0 | 34.8 / 47.8 | 50.0 / 66.7 | 21.4 / 28.6 |
