# Case-report notes (dev)

Masked case-report notes from the parent repo (data/cancer_sets: PMC-Patients, MultiCaRe), read by the hoofbeats rules reader; each note's own paper is removed from the knowledge base. A hit is any disease of the syndrome the title names. Referral: tier 1, a guideline criterion (family history, tumour result, tumour testing guideline, whole-patient); tier 2, no criterion but a high probability share on syndromes.

|  | notes | Top-10 % | family Top-1 % | family Top-3 % | family Top-10 % | referred % |
|---|---|---|---|---|---|---|
| syndrome notes | 775 | 69.2 | 48.6 | 70.5 | 83.9 | 58.6 |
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
| whole-patient criteria (incl. PREMM5) | 36.3 | 93.9 |
| tier 1: any criterion (refer) | 48.9 | 89.8 |
| tiers 1 and 2: a criterion, or a high share (refer or consider) | 58.6 | 85.3 |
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
| VHL | 51 | 69 | 41 | 61 | 73 |
| NF1 | 51 | 90 | 82 | 94 | 49 |
| Tuberous sclerosis | 47 | 79 | 72 | 85 | 47 |
| Lynch | 46 | 65 | 30 | 59 | 70 |
| HBOC | 43 | 58 | 23 | 51 | 53 |
| MEN1 | 42 | 90 | 69 | 98 | 69 |
| FAP | 40 | 42 | 15 | 35 | 52 |
| Peutz-Jeghers | 36 | 92 | 53 | 92 | 75 |
| Cowden | 35 | 80 | 43 | 83 | 71 |
| Birt-Hogg-Dube | 29 | 59 | 48 | 69 | 31 |
| Li-Fraumeni | 28 | 71 | 36 | 57 | 68 |
| Xeroderma pigmentosum | 26 | 58 | 35 | 50 | 54 |
| Gorlin | 26 | 77 | 73 | 81 | 65 |
| Ataxia-telangiectasia | 23 | 30 | 48 | 78 | 39 |
| DICER1 | 23 | 87 | 61 | 87 | 87 |
| NF2 | 22 | 73 | 36 | 73 | 36 |
| Fanconi anemia | 21 | 48 | 38 | 71 | 52 |
| Carney complex | 20 | 80 | 70 | 80 | 60 |
| Muir-Torre | 16 | 75 | 44 | 56 | 88 |
| HLRCC | 16 | 81 | 56 | 69 | 31 |
| MEN2 | 15 | 87 | 67 | 87 | 93 |
| Juvenile polyposis | 13 | 85 | 69 | 77 | 62 |
| Dyskeratosis congenita | 12 | 67 | 67 | 83 | 33 |
| Hereditary PGL/PCC | 11 | 73 | 55 | 64 | 73 |
| HDGC | 11 | 45 | 18 | 36 | 64 |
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
