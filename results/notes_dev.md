# Case-report notes (dev half)

Masked case-report notes from the parent repo (data/cancer_sets: PMC-Patients, MultiCaRe), read by the hoofbeats rules reader; each note's own paper is removed from the knowledge base. A hit is any disease of the syndrome the title names. Referral: the flag (probability share, family criteria, tumour results, whole-patient criteria).

|  | notes | Top-10 % | family Top-1 % | family Top-3 % | family Top-10 % | referred % |
|---|---|---|---|---|---|---|
| syndrome notes | 775 | 69.2 | 48.6 | 70.5 | 83.9 | 84.0 |
| other tumour notes | 577 | - | - | - | - | 69.7 |

## Separating syndrome notes from other tumour notes (AUC)

| score | AUC |
|---|---|
| probability share on syndromes | 0.62 |
| expected testing yield | 0.67 |
| PREMM5 (Lynch, Muir-Torre, CMMRD notes against other tumour notes) | 0.83 |

## By syndrome

| syndrome | notes | Top-10 % | family Top-1 % | family Top-3 % | referred % |
|---|---|---|---|---|---|
| NF1 | 51 | 90 | 82 | 94 | 75 |
| VHL | 51 | 69 | 41 | 61 | 82 |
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
| DICER1 | 23 | 87 | 61 | 87 | 100 |
| Ataxia-telangiectasia | 23 | 30 | 48 | 78 | 52 |
| NF2 | 22 | 73 | 36 | 73 | 86 |
| Fanconi anemia | 21 | 48 | 38 | 71 | 76 |
| Carney complex | 20 | 80 | 70 | 80 | 95 |
| HLRCC | 16 | 81 | 56 | 69 | 94 |
| Muir-Torre | 16 | 75 | 44 | 56 | 94 |
| MEN2 | 15 | 87 | 67 | 87 | 93 |
| Juvenile polyposis | 13 | 85 | 69 | 77 | 92 |
| Dyskeratosis congenita | 12 | 67 | 67 | 83 | 50 |
| Hereditary PGL/PCC | 11 | 73 | 55 | 64 | 64 |
| HDGC | 11 | 45 | 18 | 36 | 91 |
| Beckwith-Wiedemann | 9 | 56 | 44 | 67 | 78 |
| Werner | 9 | 44 | 78 | 78 | 67 |
| CMMRD | 9 | 67 | 33 | 44 | 100 |
| Schwannomatosis | 9 | 44 | 78 | 78 | 44 |
| Heritable retinoblastoma | 8 | 62 | 12 | 50 | 88 |
| BAP1 | 7 | 57 | 14 | 29 | 71 |
| Familial melanoma | 6 | 83 | 67 | 83 | 100 |
| Rhabdoid predisposition | 6 | 17 | 0 | 17 | 50 |
| Bloom | 4 | 0 | 0 | 50 | 50 |
| Rothmund-Thomson | 3 | 33 | 33 | 67 | 100 |
| Nijmegen breakage | 2 | 50 | 50 | 100 | 50 |
