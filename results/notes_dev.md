# Case-report notes (dev)

Masked case-report notes from the parent repo (data/cancer_sets: PMC-Patients, MultiCaRe), read by the hoofbeats rules reader; each note's own paper is removed from the knowledge base. A hit is any disease of the syndrome the title names. Referral: tier 1, a guideline criterion (family history, tumour result, tumour testing guideline, whole-patient); tier 2, no criterion but a high probability share on syndromes.

|  | notes | Top-10 % | family Top-1 % | family Top-3 % | family Top-10 % | referred % |
|---|---|---|---|---|---|---|
| syndrome notes | 775 | 69.2 | 48.6 | 70.5 | 83.9 | 64.5 |
| other tumour notes | 577 | - | - | - | - | 14.7 |

## Ranking: with and without the tumour-age and pedigree evidence

|  | family Top-1 / Top-3 / Top-10 % | Top-10 % |
|---|---|---|
| combined ranking, no tumour-age or pedigree evidence | 47.4 / 68.4 / 82.1 | 66.8 |
| with the evidence (current weights) | 48.6 / 70.5 / 83.9 | 69.2 |
| Li-Fraumeni, Lynch, HBOC notes only: without | 14.5 / 37.6 / - | - |
| Li-Fraumeni, Lynch, HBOC notes only: with | 29.1 / 55.6 / - | - |

## Referral: syndrome notes referred (sensitivity) and other tumour notes not referred (specificity)

| signal | sensitivity % | specificity % |
|---|---|---|
| probability share on syndromes >= 1.4% (the earlier flag) | 73.2 | 33.6 |
| family history criteria | 11.1 | 99.3 |
| tumour result | 2.6 | 100.0 |
| tumour testing guidelines (germline_tumours.tsv, Revised Bethesda) | 25.5 | 95.1 |
| whole-patient criteria (incl. PREMM5) | 46.8 | 93.9 |
| tier 1: any criterion (refer) | 58.6 | 89.8 |
| tiers 1 and 2: a criterion, or a high share (refer or consider) | 64.5 | 85.3 |
| expected yield >= 15% | 59.9 | 62.9 |
| expected yield >= 20% | 25.2 | 92.4 |
| expected yield >= 30% | 7.9 | 99.1 |
| expected yield >= 50% | 2.7 | 99.5 |

Other tumour notes name no syndrome or predisposition gene, but some of those patients may carry one, so specificity is a lower bound.

## Referral, one signal at a time

Cumulative. Sensitivity on syndrome notes (95% bootstrap over syndromes), its mean over syndromes (each syndrome counted once), and specificity on other tumour notes (95% bootstrap over papers).

| signals | sensitivity % (95% CI) | mean over syndromes % | specificity % (95% CI) |
|---|---|---|---|
| tumour testing guidelines (tumour type and age alone; Revised Bethesda) | 25.5 (17.1 to 34.4) | 24.5 | 95.1 (93.3 to 96.9) |
| + tumour results (MMR deficiency, SDHB, SMARCB1/SMARCA4 loss, DICER1) | 26.3 (17.4 to 35.6) | 24.8 | 95.1 (93.3 to 96.9) |
| + family history criteria = published guideline rules | 30.7 (21.6 to 39.8) | 28.3 | 94.8 (92.9 to 96.5) |
| + several primaries, tumour pairs, polyp counts, childhood checklist | 44.4 (36.1 to 52.3) | 43.3 | 92.7 (90.6 to 94.6) |
| + syndrome diagnostic criteria (NF1, TSC, NF2, BHD, HLRCC, Gorlin, Carney, A-T, DC, HDGC, JPS) | 55.9 (50.0 to 61.5) | 53.8 | 92.5 (90.4 to 94.5) |
| + PREMM5 = tier 1 | 58.6 (52.8 to 63.8) | 56.0 | 89.8 (87.2 to 92.2) |
| + tier 2: 85% or more of the probability on syndromes | 64.5 (59.8 to 69.1) | 61.6 | 85.3 (82.2 to 88.3) |
| reference: probability share on syndromes >= 1.4% | 73.2 (67.3 to 78.2) | 67.9 | 33.6 (29.9 to 37.7) |

## Syndrome notes that already reveal the diagnosis

A cue is a syndrome abbreviation or eponym, inheritance wording or a genetic test result in the note (hoofbeats/cancer_sets.cues). 54.6% of syndrome notes and 2.1% of other tumour notes have one. Notes with a cue describe a known diagnosis, usually more fully, so the no-cue row is the better estimate for an undiagnosed patient.

| syndrome notes | notes | tier 1 % | tiers 1 and 2 % | family Top-1 % | family Top-3 % |
|---|---|---|---|---|---|
| no cue (closest to an undiagnosed patient) | 352 | 53.7 | 58.2 | 45.5 | 69.3 |
| a cue | 423 | 62.6 | 69.7 | 51.3 | 71.4 |
| all | 775 | 58.6 | 64.5 | 48.6 | 70.5 |

## Separating syndrome notes from other tumour notes (AUC)

| score | AUC |
|---|---|
| probability share on syndromes | 0.62 |
| expected testing yield | 0.67 |
| PREMM5 (Lynch, Muir-Torre, CMMRD notes against other tumour notes) | 0.83 |

## By syndrome

| syndrome | notes | Top-10 % | family Top-1 % | family Top-3 % | referred % |
|---|---|---|---|---|---|
| VHL | 51 | 69 | 41 | 61 | 73 |
| NF1 | 51 | 90 | 82 | 94 | 73 |
| Tuberous sclerosis | 47 | 79 | 72 | 85 | 68 |
| Lynch | 46 | 65 | 30 | 59 | 70 |
| HBOC | 43 | 58 | 23 | 51 | 53 |
| MEN1 | 42 | 90 | 69 | 98 | 69 |
| FAP | 40 | 42 | 15 | 35 | 52 |
| Peutz-Jeghers | 36 | 92 | 53 | 92 | 75 |
| Cowden | 35 | 80 | 43 | 83 | 71 |
| Birt-Hogg-Dube | 29 | 59 | 48 | 69 | 52 |
| Li-Fraumeni | 28 | 71 | 36 | 57 | 68 |
| Xeroderma pigmentosum | 26 | 58 | 35 | 50 | 54 |
| Gorlin | 26 | 77 | 73 | 81 | 69 |
| Ataxia-telangiectasia | 23 | 30 | 48 | 78 | 57 |
| DICER1 | 23 | 87 | 61 | 87 | 87 |
| NF2 | 22 | 73 | 36 | 73 | 41 |
| Fanconi anemia | 21 | 48 | 38 | 71 | 52 |
| Carney complex | 20 | 80 | 70 | 80 | 80 |
| Muir-Torre | 16 | 75 | 44 | 56 | 88 |
| HLRCC | 16 | 81 | 56 | 69 | 56 |
| MEN2 | 15 | 87 | 67 | 87 | 93 |
| Juvenile polyposis | 13 | 85 | 69 | 77 | 69 |
| Dyskeratosis congenita | 12 | 67 | 67 | 83 | 42 |
| Hereditary PGL/PCC | 11 | 73 | 55 | 64 | 73 |
| HDGC | 11 | 45 | 18 | 36 | 82 |
| Schwannomatosis | 9 | 44 | 78 | 78 | 11 |
| Werner | 9 | 44 | 78 | 78 | 22 |
| CMMRD | 9 | 67 | 33 | 44 | 100 |
| Beckwith-Wiedemann | 9 | 56 | 44 | 67 | 44 |
| Heritable retinoblastoma | 8 | 62 | 12 | 50 | 62 |
| BAP1 | 7 | 57 | 14 | 29 | 29 |
| Rhabdoid predisposition | 6 | 17 | 0 | 17 | 50 |
| Familial melanoma | 6 | 83 | 67 | 83 | 33 |
| Bloom | 4 | 0 | 0 | 50 | 50 |
| Rothmund-Thomson | 3 | 33 | 33 | 67 | 100 |
| Nijmegen breakage | 2 | 50 | 50 | 100 | 50 |
