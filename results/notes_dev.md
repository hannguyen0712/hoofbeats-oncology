# Case-report notes (dev)

Masked case-report notes from the parent repo (data/cancer_sets: PMC-Patients, MultiCaRe), read by the hoofbeats rules reader; each note's own paper is removed from the knowledge base. A hit is any disease of the syndrome the title names. Referral: the flag (probability share, family criteria, tumour results, whole-patient criteria).

|  | notes | Top-10 % | family Top-1 % | family Top-3 % | family Top-10 % | referred % |
|---|---|---|---|---|---|---|
| syndrome notes | 775 | 69.2 | 48.6 | 70.5 | 83.9 | 84.0 |
| other tumour notes | 577 | - | - | - | - | 69.7 |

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
| probability share on syndromes >= threshold | 73.2 | 33.6 |
| family history criteria | 11.1 | 99.3 |
| tumour result | 2.6 | 100.0 |
| whole-patient criteria (incl. PREMM5) | 36.3 | 93.9 |
| any of these (the referral flag) | 84.0 | 30.3 |
| expected yield >= 15% | 59.9 | 62.9 |
| expected yield >= 20% | 25.2 | 92.4 |
| expected yield >= 30% | 7.9 | 99.1 |
| expected yield >= 50% | 2.7 | 99.5 |

Other tumour notes name no syndrome or predisposition gene, but some of those patients may carry one, so specificity is a lower bound.

## Separating syndrome notes from other tumour notes (AUC)

| score | AUC |
|---|---|
| probability share on syndromes | 0.62 |
| expected testing yield | 0.67 |
| PREMM5 (Lynch, Muir-Torre, CMMRD notes against other tumour notes) | 0.83 |

## By syndrome

| syndrome | notes | Top-10 % | family Top-1 % | family Top-3 % | referred % |
|---|---|---|---|---|---|
| VHL | 51 | 69 | 41 | 61 | 82 |
| NF1 | 51 | 90 | 82 | 94 | 75 |
| Tuberous sclerosis | 47 | 79 | 72 | 85 | 83 |
| Lynch | 46 | 65 | 30 | 59 | 98 |
| HBOC | 43 | 58 | 23 | 51 | 81 |
| MEN1 | 42 | 90 | 69 | 98 | 83 |
| FAP | 40 | 42 | 15 | 35 | 88 |
| Peutz-Jeghers | 36 | 92 | 53 | 92 | 92 |
| Cowden | 35 | 80 | 43 | 83 | 97 |
| Birt-Hogg-Dube | 29 | 59 | 48 | 69 | 76 |
| Li-Fraumeni | 28 | 71 | 36 | 57 | 100 |
| Xeroderma pigmentosum | 26 | 58 | 35 | 50 | 85 |
| Gorlin | 26 | 77 | 73 | 81 | 85 |
| Ataxia-telangiectasia | 23 | 30 | 48 | 78 | 52 |
| DICER1 | 23 | 87 | 61 | 87 | 100 |
| NF2 | 22 | 73 | 36 | 73 | 86 |
| Fanconi anemia | 21 | 48 | 38 | 71 | 76 |
| Carney complex | 20 | 80 | 70 | 80 | 95 |
| Muir-Torre | 16 | 75 | 44 | 56 | 94 |
| HLRCC | 16 | 81 | 56 | 69 | 94 |
| MEN2 | 15 | 87 | 67 | 87 | 93 |
| Juvenile polyposis | 13 | 85 | 69 | 77 | 92 |
| Dyskeratosis congenita | 12 | 67 | 67 | 83 | 50 |
| Hereditary PGL/PCC | 11 | 73 | 55 | 64 | 64 |
| HDGC | 11 | 45 | 18 | 36 | 91 |
| Schwannomatosis | 9 | 44 | 78 | 78 | 44 |
| Werner | 9 | 44 | 78 | 78 | 67 |
| CMMRD | 9 | 67 | 33 | 44 | 100 |
| Beckwith-Wiedemann | 9 | 56 | 44 | 67 | 78 |
| Heritable retinoblastoma | 8 | 62 | 12 | 50 | 88 |
| BAP1 | 7 | 57 | 14 | 29 | 71 |
| Rhabdoid predisposition | 6 | 17 | 0 | 17 | 50 |
| Familial melanoma | 6 | 83 | 67 | 83 | 100 |
| Bloom | 4 | 0 | 0 | 50 | 50 |
| Rothmund-Thomson | 3 | 33 | 33 | 67 | 100 |
| Nijmegen breakage | 2 | 50 | 50 | 100 | 50 |
