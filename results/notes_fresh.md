# Case-report notes (fresh)

A fresh set: papers never used before, selected by eval_cancer_sets.py filter --fresh; run once. Masked case-report notes from the parent repo (data/cancer_sets: PMC-Patients, MultiCaRe), read by the hoofbeats rules reader; each note's own paper is removed from the knowledge base. A hit is any disease of the syndrome the title names. Referral: tier 1, a guideline criterion (family history, tumour result, tumour testing guideline, whole-patient); tier 2, no criterion but a high probability share on syndromes.

|  | notes | Top-10 % | family Top-1 % | family Top-3 % | family Top-10 % | referred % |
|---|---|---|---|---|---|---|
| syndrome notes | 392 | 73.5 | 64.5 | 77.3 | 87.2 | 57.7 |
| other tumour notes | 1195 | - | - | - | - | 12.9 |

## Ranking: with and without the tumour-age and pedigree evidence

|  | family Top-1 / Top-3 / Top-10 % | Top-10 % |
|---|---|---|
| combined ranking, no tumour-age or pedigree evidence | 61.0 / 74.5 / 87.0 | 71.9 |
| with the evidence (current weights) | 64.5 / 77.3 / 87.2 | 73.5 |
| Li-Fraumeni, Lynch, HBOC notes only: without | 13.8 / 34.5 / - | - |
| Li-Fraumeni, Lynch, HBOC notes only: with | 58.6 / 75.9 / - | - |

## Referral: syndrome notes referred (sensitivity) and other tumour notes not referred (specificity)

| signal | sensitivity % | specificity % |
|---|---|---|
| probability share on syndromes >= 1.4% (the earlier flag) | 76.5 | 35.5 |
| family history criteria | 8.2 | 99.7 |
| tumour result | 1.8 | 100.0 |
| tumour testing guidelines (germline_tumours.tsv, Revised Bethesda) | 17.6 | 95.1 |
| whole-patient criteria (incl. PREMM5) | 45.4 | 94.2 |
| tier 1: any criterion (refer) | 50.5 | 90.5 |
| tiers 1 and 2: a criterion, or a high share (refer or consider) | 57.7 | 87.1 |
| expected yield >= 15% | 61.0 | 62.7 |
| expected yield >= 20% | 30.4 | 91.3 |
| expected yield >= 30% | 5.4 | 99.0 |
| expected yield >= 50% | 2.8 | 99.7 |

Other tumour notes name no syndrome or predisposition gene, but some of those patients may carry one, so specificity is a lower bound.

## Separating syndrome notes from other tumour notes (AUC)

| score | AUC |
|---|---|
| probability share on syndromes | 0.65 |
| expected testing yield | 0.68 |
| PREMM5 (Lynch, Muir-Torre, CMMRD notes against other tumour notes) | 0.90 |

## By syndrome

| syndrome | notes | Top-10 % | family Top-1 % | family Top-3 % | referred % |
|---|---|---|---|---|---|
| NF1 | 110 | 79 | 75 | 81 | 45 |
| Tuberous sclerosis | 82 | 89 | 88 | 91 | 71 |
| Gorlin | 41 | 59 | 54 | 68 | 37 |
| VHL | 28 | 64 | 50 | 61 | 75 |
| MEN1 | 26 | 85 | 65 | 85 | 73 |
| Lynch | 24 | 83 | 62 | 83 | 79 |
| FAP | 16 | 50 | 12 | 38 | 69 |
| Xeroderma pigmentosum | 11 | 27 | 18 | 45 | 36 |
| Peutz-Jeghers | 10 | 70 | 50 | 70 | 60 |
| Birt-Hogg-Dube | 9 | 67 | 44 | 100 | 89 |
| Fanconi anemia | 6 | 33 | 33 | 67 | 17 |
| HBOC | 4 | 25 | 25 | 25 | 25 |
| Cowden | 4 | 25 | 25 | 25 | 50 |
| Familial melanoma | 3 | 67 | 33 | 67 | 67 |
| Juvenile polyposis | 3 | 33 | 100 | 100 | 0 |
| Dyskeratosis congenita | 2 | 50 | 0 | 100 | 0 |
| DICER1 | 2 | 100 | 100 | 100 | 100 |
| Carney complex | 2 | 100 | 50 | 50 | 0 |
| Werner | 1 | 100 | 0 | 100 | 100 |
| Rhabdoid predisposition | 1 | 100 | 0 | 100 | 100 |
| Ataxia-telangiectasia | 1 | 0 | 100 | 100 | 0 |
| Muir-Torre | 1 | 100 | 100 | 100 | 100 |
| MEN2 | 1 | 100 | 100 | 100 | 100 |
| Li-Fraumeni | 1 | 100 | 100 | 100 | 100 |
| HDGC | 1 | 100 | 100 | 100 | 100 |
| CMMRD | 1 | 100 | 100 | 100 | 100 |
| HLRCC | 1 | 100 | 100 | 100 | 100 |
