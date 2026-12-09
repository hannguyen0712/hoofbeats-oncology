# Numbers

Every number quoted in the README and the paper, with the results file it comes from (`python -m onco numbers`). Nothing is scored again.

| key | value | what | source |
|---|---|---|---|
| notesDevSyndrome | 775 | case-report notes, dev: syndrome notes | results/notes_dev_cases.csv |
| notesDevOther | 577 | case-report notes, dev: other tumour notes | results/notes_dev_cases.csv |
| notesDevPapers | 1256 | case-report notes, dev: papers | results/notes_dev_cases.csv |
| notesDevTierOneSens | 55.7 | case-report notes, dev: TierOne sensitivity % | results/notes_dev_cases.csv |
| notesDevTierOneSensCI | 49.1 to 61.5 | case-report notes, dev: TierOne sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevTierOneSpec | 89.8 | case-report notes, dev: TierOne specificity % | results/notes_dev_cases.csv |
| notesDevTierOneSpecCI | 87.2 to 92.2 | case-report notes, dev: TierOne specificity, 95% interval over papers | results/notes_dev_cases.csv |
| notesDevTierBothSens | 63.0 | case-report notes, dev: TierBoth sensitivity % | results/notes_dev_cases.csv |
| notesDevTierBothSensCI | 57.9 to 67.4 | case-report notes, dev: TierBoth sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevTierBothSpec | 85.3 | case-report notes, dev: TierBoth specificity % | results/notes_dev_cases.csv |
| notesDevTierBothSpecCI | 82.2 to 88.3 | case-report notes, dev: TierBoth specificity, 95% interval over papers | results/notes_dev_cases.csv |
| notesDevShareFlagSens | 73.2 | case-report notes, dev: ShareFlag sensitivity % | results/notes_dev_cases.csv |
| notesDevShareFlagSensCI | 67.3 to 78.2 | case-report notes, dev: ShareFlag sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevShareFlagSpec | 33.6 | case-report notes, dev: ShareFlag specificity % | results/notes_dev_cases.csv |
| notesDevShareFlagSpecCI | 29.9 to 37.7 | case-report notes, dev: ShareFlag specificity, 95% interval over papers | results/notes_dev_cases.csv |
| notesDevAucShare | 0.62 | case-report notes, dev: AUC, probability share on syndromes | results/notes_dev_cases.csv |
| notesDevAucYield | 0.67 | case-report notes, dev: AUC, expected yield | results/notes_dev_cases.csv |
| notesDevAucPremm | 0.83 | case-report notes, dev: AUC, PREMM5 (Lynch-family notes) | results/notes_dev_cases.csv |
| notesDevFamWithoutTopOne | 47.4 | case-report notes, dev: family Top-1 %, without the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevFamWithoutTopThree | 68.4 | case-report notes, dev: family Top-3 %, without the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevFamWithoutTopTen | 82.1 | case-report notes, dev: family Top-10 %, without the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevTargetWithoutTopOne | 14.5 | case-report notes, dev: Li-Fraumeni, Lynch and HBOC notes (117): family Top-1 %, without the evidence | results/notes_dev_cases.csv |
| notesDevFamWithTopOne | 48.6 | case-report notes, dev: family Top-1 %, with the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevFamWithTopThree | 70.5 | case-report notes, dev: family Top-3 %, with the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevFamWithTopTen | 83.9 | case-report notes, dev: family Top-10 %, with the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevTargetWithTopOne | 29.1 | case-report notes, dev: Li-Fraumeni, Lynch and HBOC notes (117): family Top-1 %, with the evidence | results/notes_dev_cases.csv |
| notesDevTargetN | 117 | case-report notes, dev: Li-Fraumeni, Lynch and HBOC notes | results/notes_dev_cases.csv |
| notesDevCuePct | 54.6 | case-report notes, dev: syndrome notes with a cue % | results/notes_dev_cases.csv |
| notesDevNoCueN | 352 | case-report notes, dev: syndrome notes, NoCue | results/notes_dev_cases.csv |
| notesDevNoCueTierOneSens | 51.7 | case-report notes, dev: tier 1 sensitivity %, NoCue | results/notes_dev_cases.csv |
| notesDevNoCueTierOneSensCI | 43.3 to 59.5 | case-report notes, dev: tier 1 sensitivity, 95% interval, NoCue | results/notes_dev_cases.csv |
| notesDevCueN | 423 | case-report notes, dev: syndrome notes, Cue | results/notes_dev_cases.csv |
| notesDevCueTierOneSens | 59.1 | case-report notes, dev: tier 1 sensitivity %, Cue | results/notes_dev_cases.csv |
| notesDevCueTierOneSensCI | 50.5 to 66.5 | case-report notes, dev: tier 1 sensitivity, 95% interval, Cue | results/notes_dev_cases.csv |
| notesDevPublishedSens | 30.7 | case-report notes, dev: published guideline rules alone: sensitivity % | results/notes_dev_cases.csv |
| notesDevPublishedSpec | 94.8 | case-report notes, dev: published guideline rules alone: specificity % | results/notes_dev_cases.csv |
| notesFreshSyndrome | 392 | case-report notes, fresh: syndrome notes | results/notes_fresh_cases.csv |
| notesFreshOther | 1195 | case-report notes, fresh: other tumour notes | results/notes_fresh_cases.csv |
| notesFreshPapers | 1544 | case-report notes, fresh: papers | results/notes_fresh_cases.csv |
| notesFreshTierOneSens | 50.5 | case-report notes, fresh: TierOne sensitivity % | results/notes_fresh_cases.csv |
| notesFreshTierOneSensCI | 37.7 to 64.7 | case-report notes, fresh: TierOne sensitivity, 95% interval over syndromes | results/notes_fresh_cases.csv |
| notesFreshTierOneSpec | 90.5 | case-report notes, fresh: TierOne specificity % | results/notes_fresh_cases.csv |
| notesFreshTierOneSpecCI | 88.8 to 92.2 | case-report notes, fresh: TierOne specificity, 95% interval over papers | results/notes_fresh_cases.csv |
| notesFreshTierBothSens | 57.7 | case-report notes, fresh: TierBoth sensitivity % | results/notes_fresh_cases.csv |
| notesFreshTierBothSensCI | 47.0 to 69.6 | case-report notes, fresh: TierBoth sensitivity, 95% interval over syndromes | results/notes_fresh_cases.csv |
| notesFreshTierBothSpec | 87.1 | case-report notes, fresh: TierBoth specificity % | results/notes_fresh_cases.csv |
| notesFreshTierBothSpecCI | 85.1 to 89.0 | case-report notes, fresh: TierBoth specificity, 95% interval over papers | results/notes_fresh_cases.csv |
| notesFreshShareFlagSens | 76.5 | case-report notes, fresh: ShareFlag sensitivity % | results/notes_fresh_cases.csv |
| notesFreshShareFlagSensCI | 71.0 to 81.6 | case-report notes, fresh: ShareFlag sensitivity, 95% interval over syndromes | results/notes_fresh_cases.csv |
| notesFreshShareFlagSpec | 35.5 | case-report notes, fresh: ShareFlag specificity % | results/notes_fresh_cases.csv |
| notesFreshShareFlagSpecCI | 32.8 to 38.2 | case-report notes, fresh: ShareFlag specificity, 95% interval over papers | results/notes_fresh_cases.csv |
| notesFreshAucShare | 0.65 | case-report notes, fresh: AUC, probability share on syndromes | results/notes_fresh_cases.csv |
| notesFreshAucYield | 0.68 | case-report notes, fresh: AUC, expected yield | results/notes_fresh_cases.csv |
| notesFreshAucPremm | 0.90 | case-report notes, fresh: AUC, PREMM5 (Lynch-family notes) | results/notes_fresh_cases.csv |
| notesFreshFamWithoutTopOne | 61.0 | case-report notes, fresh: family Top-1 %, without the tumour-age and pedigree evidence | results/notes_fresh_cases.csv |
| notesFreshFamWithoutTopThree | 74.5 | case-report notes, fresh: family Top-3 %, without the tumour-age and pedigree evidence | results/notes_fresh_cases.csv |
| notesFreshFamWithoutTopTen | 87.0 | case-report notes, fresh: family Top-10 %, without the tumour-age and pedigree evidence | results/notes_fresh_cases.csv |
| notesFreshTargetWithoutTopOne | 13.8 | case-report notes, fresh: Li-Fraumeni, Lynch and HBOC notes (29): family Top-1 %, without the evidence | results/notes_fresh_cases.csv |
| notesFreshFamWithTopOne | 64.5 | case-report notes, fresh: family Top-1 %, with the tumour-age and pedigree evidence | results/notes_fresh_cases.csv |
| notesFreshFamWithTopThree | 77.3 | case-report notes, fresh: family Top-3 %, with the tumour-age and pedigree evidence | results/notes_fresh_cases.csv |
| notesFreshFamWithTopTen | 87.2 | case-report notes, fresh: family Top-10 %, with the tumour-age and pedigree evidence | results/notes_fresh_cases.csv |
| notesFreshTargetWithTopOne | 58.6 | case-report notes, fresh: Li-Fraumeni, Lynch and HBOC notes (29): family Top-1 %, with the evidence | results/notes_fresh_cases.csv |
| notesFreshTargetN | 29 | case-report notes, fresh: Li-Fraumeni, Lynch and HBOC notes | results/notes_fresh_cases.csv |
| notesFreshPublishedSens | 22.4 | case-report notes, fresh: published guideline rules alone: sensitivity % | results/notes_fresh_cases.csv |
| notesFreshPublishedSpec | 95.1 | case-report notes, fresh: published guideline rules alone: specificity % | results/notes_fresh_cases.csv |
| tpAllCarriersN | 890 | TP53 test families, all carriers: carriers | results/tp53_test_cases.csv |
| tpAllCarriersWithoutTopOne | 16.0 | TP53, all carriers: Li-Fraumeni family Top-1 %, without the evidence | results/tp53_test_cases.csv |
| tpAllCarriersWithoutTopThree | 25.4 | TP53, all carriers: Li-Fraumeni family Top-3 %, without the evidence | results/tp53_test_cases.csv |
| tpAllCarriersWithoutTopTen | 81.1 | TP53, all carriers: Li-Fraumeni family Top-10 %, without the evidence | results/tp53_test_cases.csv |
| tpAllCarriersWithTopOne | 26.0 | TP53, all carriers: Li-Fraumeni family Top-1 %, with the evidence | results/tp53_test_cases.csv |
| tpAllCarriersWithTopThree | 41.0 | TP53, all carriers: Li-Fraumeni family Top-3 %, with the evidence | results/tp53_test_cases.csv |
| tpAllCarriersWithTopTen | 86.2 | TP53, all carriers: Li-Fraumeni family Top-10 %, with the evidence | results/tp53_test_cases.csv |
| tpAllCarriersReferred | 66.0 | TP53, all carriers: referred % | results/tp53_test_cases.csv |
| tpAllCarriersChompret | 25.1 | TP53, all carriers: Chompret met % | results/tp53_test_cases.csv |
| tpProbandsN | 628 | TP53 test families, probands: carriers | results/tp53_test_cases.csv |
| tpProbandsWithoutTopOne | 17.8 | TP53, probands: Li-Fraumeni family Top-1 %, without the evidence | results/tp53_test_cases.csv |
| tpProbandsWithoutTopThree | 24.5 | TP53, probands: Li-Fraumeni family Top-3 %, without the evidence | results/tp53_test_cases.csv |
| tpProbandsWithoutTopTen | 79.6 | TP53, probands: Li-Fraumeni family Top-10 %, without the evidence | results/tp53_test_cases.csv |
| tpProbandsWithTopOne | 25.3 | TP53, probands: Li-Fraumeni family Top-1 %, with the evidence | results/tp53_test_cases.csv |
| tpProbandsWithTopThree | 37.9 | TP53, probands: Li-Fraumeni family Top-3 %, with the evidence | results/tp53_test_cases.csv |
| tpProbandsWithTopTen | 82.5 | TP53, probands: Li-Fraumeni family Top-10 %, with the evidence | results/tp53_test_cases.csv |
| tpProbandsReferred | 64.3 | TP53, probands: referred % | results/tp53_test_cases.csv |
| tpProbandsChompret | 22.3 | TP53, probands: Chompret met % | results/tp53_test_cases.csv |
| tpOneTumourN | 604 | TP53 test families, one tumour: carriers | results/tp53_test_cases.csv |
| tpOneTumourWithoutTopOne | 16.7 | TP53, one tumour: Li-Fraumeni family Top-1 %, without the evidence | results/tp53_test_cases.csv |
| tpOneTumourWithoutTopThree | 24.3 | TP53, one tumour: Li-Fraumeni family Top-3 %, without the evidence | results/tp53_test_cases.csv |
| tpOneTumourWithoutTopTen | 81.3 | TP53, one tumour: Li-Fraumeni family Top-10 %, without the evidence | results/tp53_test_cases.csv |
| tpOneTumourWithTopOne | 22.8 | TP53, one tumour: Li-Fraumeni family Top-1 %, with the evidence | results/tp53_test_cases.csv |
| tpOneTumourWithTopThree | 36.6 | TP53, one tumour: Li-Fraumeni family Top-3 %, with the evidence | results/tp53_test_cases.csv |
| tpOneTumourWithTopTen | 86.6 | TP53, one tumour: Li-Fraumeni family Top-10 %, with the evidence | results/tp53_test_cases.csv |
| tpOneTumourReferred | 60.3 | TP53, one tumour: referred % | results/tp53_test_cases.csv |
| tpOneTumourChompret | 21.9 | TP53, one tumour: Chompret met % | results/tp53_test_cases.csv |
| tpTwoOrMoreTumoursN | 286 | TP53 test families, two or more tumours: carriers | results/tp53_test_cases.csv |
| tpTwoOrMoreTumoursWithoutTopOne | 14.3 | TP53, two or more tumours: Li-Fraumeni family Top-1 %, without the evidence | results/tp53_test_cases.csv |
| tpTwoOrMoreTumoursWithoutTopThree | 27.6 | TP53, two or more tumours: Li-Fraumeni family Top-3 %, without the evidence | results/tp53_test_cases.csv |
| tpTwoOrMoreTumoursWithoutTopTen | 80.8 | TP53, two or more tumours: Li-Fraumeni family Top-10 %, without the evidence | results/tp53_test_cases.csv |
| tpTwoOrMoreTumoursWithTopOne | 32.5 | TP53, two or more tumours: Li-Fraumeni family Top-1 %, with the evidence | results/tp53_test_cases.csv |
| tpTwoOrMoreTumoursWithTopThree | 50.3 | TP53, two or more tumours: Li-Fraumeni family Top-3 %, with the evidence | results/tp53_test_cases.csv |
| tpTwoOrMoreTumoursWithTopTen | 85.3 | TP53, two or more tumours: Li-Fraumeni family Top-10 %, with the evidence | results/tp53_test_cases.csv |
| tpTwoOrMoreTumoursReferred | 78.0 | TP53, two or more tumours: referred % | results/tp53_test_cases.csv |
| tpTwoOrMoreTumoursChompret | 31.8 | TP53, two or more tumours: Chompret met % | results/tp53_test_cases.csv |
| tpFirstTumourBeforeN | 301 | TP53 test families, first tumour before 18: carriers | results/tp53_test_cases.csv |
| tpFirstTumourBeforeWithoutTopOne | 36.5 | TP53, first tumour before 18: Li-Fraumeni family Top-1 %, without the evidence | results/tp53_test_cases.csv |
| tpFirstTumourBeforeWithoutTopThree | 50.5 | TP53, first tumour before 18: Li-Fraumeni family Top-3 %, without the evidence | results/tp53_test_cases.csv |
| tpFirstTumourBeforeWithoutTopTen | 79.7 | TP53, first tumour before 18: Li-Fraumeni family Top-10 %, without the evidence | results/tp53_test_cases.csv |
| tpFirstTumourBeforeWithTopOne | 46.2 | TP53, first tumour before 18: Li-Fraumeni family Top-1 %, with the evidence | results/tp53_test_cases.csv |
| tpFirstTumourBeforeWithTopThree | 65.1 | TP53, first tumour before 18: Li-Fraumeni family Top-3 %, with the evidence | results/tp53_test_cases.csv |
| tpFirstTumourBeforeWithTopTen | 85.7 | TP53, first tumour before 18: Li-Fraumeni family Top-10 %, with the evidence | results/tp53_test_cases.csv |
| tpFirstTumourBeforeReferred | 74.8 | TP53, first tumour before 18: referred % | results/tp53_test_cases.csv |
| tpFirstTumourBeforeChompret | 38.2 | TP53, first tumour before 18: Chompret met % | results/tp53_test_cases.csv |
| tpWithRelativesCancersN | 426 | TP53 test families, with relatives' cancers: carriers | results/tp53_test_cases.csv |
| tpWithRelativesCancersWithoutTopOne | 17.1 | TP53, with relatives' cancers: Li-Fraumeni family Top-1 %, without the evidence | results/tp53_test_cases.csv |
| tpWithRelativesCancersWithoutTopThree | 30.8 | TP53, with relatives' cancers: Li-Fraumeni family Top-3 %, without the evidence | results/tp53_test_cases.csv |
| tpWithRelativesCancersWithoutTopTen | 86.4 | TP53, with relatives' cancers: Li-Fraumeni family Top-10 %, without the evidence | results/tp53_test_cases.csv |
| tpWithRelativesCancersWithTopOne | 35.9 | TP53, with relatives' cancers: Li-Fraumeni family Top-1 %, with the evidence | results/tp53_test_cases.csv |
| tpWithRelativesCancersWithTopThree | 59.4 | TP53, with relatives' cancers: Li-Fraumeni family Top-3 %, with the evidence | results/tp53_test_cases.csv |
| tpWithRelativesCancersWithTopTen | 94.1 | TP53, with relatives' cancers: Li-Fraumeni family Top-10 %, with the evidence | results/tp53_test_cases.csv |
| tpWithRelativesCancersReferred | 73.9 | TP53, with relatives' cancers: referred % | results/tp53_test_cases.csv |
| tpWithRelativesCancersChompret | 52.3 | TP53, with relatives' cancers: Chompret met % | results/tp53_test_cases.csv |

## onetime

|  | dev | fresh |
|---|---|---|
| syndrome / other tumour notes | 775 / 577 | 392 / 1195 |
| tier 1 (refer): sensitivity / specificity % | 55.7 / 89.8 | 50.5 / 90.5 |
| tiers 1 and 2: sensitivity / specificity % | 63.0 / 85.3 | 57.7 / 87.1 |
| tier 1 sensitivity, notes without / with a cue % | 51.7 / 59.1 | – / – |
| earlier share flag (superseded): sensitivity / specificity % | 73.2 / 33.6 | 76.5 / 35.5 |
| AUC: probability share / expected yield / PREMM5 | 0.62 / 0.67 / 0.83 | 0.65 / 0.68 / 0.90 |
| family Top-1 / Top-3 %, without → with the tumour-age and pedigree evidence | 47.4 → 48.6 / 68.4 → 70.5 | 61.0 → 64.5 / 74.5 → 77.3 |
| Li-Fraumeni, Lynch and HBOC notes: family Top-1 % | 14.5 → 29.1 (n = 117) | 13.8 → 58.6 (n = 29) |

## heldout

| method | CPS, tumour reported | CPS, no tumour yet | other tumour patients |
|---|---|---|---|
| ranker | – / – | – / – | – / – |
| combined | – / – | – / – | – / – |
| combined, rank among CPS only | – / – | – / – | – |
| combined, rank among syndrome families | – / – | – / – | – |
| ranker + gene | – / – | – / – | – / – |
| combined + gene | – / – | – / – | – / – |

## heldout-referral

| held-out measure | value |
|---|---|
| referral, tier 1 (a criterion): sensitivity, CPS patients | –% (–) |
| referral, tier 1: specificity, other tumour patients | –% (–) |
| referral, tiers 1 and 2: sensitivity, CPS patients | –% (–) |
| referral, tiers 1 and 2: specificity, other tumour patients | –% (–) |
| published patients without cancer referred (control) | –% (– of –) |
| causal gene among suggested genes, top 10 only | –% |
| causal gene among suggested genes, with syndrome families | –% (dev –%) |

## tp53

| carriers | n | Top-1 % | Top-3 % | Top-10 % | referred % | Chompret met % |
|---|---|---|---|---|---|---|
| all carriers | 890 | 16.0 → 26.0 | 25.4 → 41.0 | 81.1 → 86.2 | 66.0 | 25.1 |
| probands | 628 | 17.8 → 25.3 | 24.5 → 37.9 | 79.6 → 82.5 | 64.3 | 22.3 |
| one tumour | 604 | 16.7 → 22.8 | 24.3 → 36.6 | 81.3 → 86.6 | 60.3 | 21.9 |
| two or more tumours | 286 | 14.3 → 32.5 | 27.6 → 50.3 | 80.8 → 85.3 | 78.0 | 31.8 |
| first tumour before 18 | 301 | 36.5 → 46.2 | 50.5 → 65.1 | 79.7 → 85.7 | 74.8 | 38.2 |
| with relatives' cancers | 426 | 17.1 → 35.9 | 30.8 → 59.4 | 86.4 → 94.1 | 73.9 | 52.3 |
