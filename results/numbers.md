# Numbers

Every number quoted in the README and the paper, with the results file it comes from (`python -m onco numbers`). Nothing is scored again.

| key | value | what | source |
|---|---|---|---|
| ppDevTierOneSens | 18.0 | Phenopacket Store dev: referral, tier 1 (a criterion), sensitivity, CPS patients | results/evaluation.json |
| ppDevTierOneSensCI | 1.9 to 41.4 | 95% interval of the above | results/evaluation.json |
| ppDevTierOneSpec | 100.0 | Phenopacket Store dev: referral, tier 1 (a criterion), specificity, other tumour patients | results/evaluation.json |
| ppDevTierOneSpecCI | 100.0 to 100.0 | 95% interval of the above | results/evaluation.json |
| ppDevTierBothSens | 28.8 | Phenopacket Store dev: referral, tiers 1 and 2, sensitivity, CPS patients | results/evaluation.json |
| ppDevTierBothSensCI | 12.9 to 51.0 | 95% interval of the above | results/evaluation.json |
| ppDevTierBothSpec | 100.0 | Phenopacket Store dev: referral, tiers 1 and 2, specificity, other tumour patients | results/evaluation.json |
| ppDevTierBothSpecCI | 100.0 to 100.0 | 95% interval of the above | results/evaluation.json |
| ppDevPanelTop | 68.5 | Phenopacket Store dev: causal gene in the suggested genes (top) | results/evaluation.json |
| ppDevPanelFamilies | 93.7 | Phenopacket Store dev: causal gene in the suggested genes (families) | results/evaluation.json |
| ppDevCpsRankerTopOne | 11.1 | Phenopacket Store dev, cps: ranker, Top-1 % | results/evaluation.json |
| ppDevCpsRankerTopTen | 38.1 | Phenopacket Store dev, cps: ranker, Top-10 % | results/evaluation.json |
| ppDevCpsCombinedTopOne | 39.7 | Phenopacket Store dev, cps: combined, Top-1 % | results/evaluation.json |
| ppDevCpsCombinedTopTen | 66.7 | Phenopacket Store dev, cps: combined, Top-10 % | results/evaluation.json |
| ppDevCpsRankerGeneTopOne | 44.4 | Phenopacket Store dev, cps: ranker + gene, Top-1 % | results/evaluation.json |
| ppDevCpsRankerGeneTopTen | 63.5 | Phenopacket Store dev, cps: ranker + gene, Top-10 % | results/evaluation.json |
| ppDevCpsCombinedGeneTopOne | 90.5 | Phenopacket Store dev, cps: combined + gene, Top-1 % | results/evaluation.json |
| ppDevCpsCombinedGeneTopTen | 100.0 | Phenopacket Store dev, cps: combined + gene, Top-10 % | results/evaluation.json |
| ppDevCpsAmongSyndromesTopOne | 47.6 | Phenopacket Store dev, cps: combined, rank among syndromes only, Top-1 % | results/evaluation.json |
| ppDevCpsAmongSyndromesTopTen | 82.5 | Phenopacket Store dev, cps: combined, rank among syndromes only, Top-10 % | results/evaluation.json |
| ppDevCpsAmongFamiliesTopOne | 82.5 | Phenopacket Store dev, cps: combined, rank among syndrome families, Top-1 % | results/evaluation.json |
| ppDevCpsAmongFamiliesTopTen | 100.0 | Phenopacket Store dev, cps: combined, rank among syndrome families, Top-10 % | results/evaluation.json |
| ppDevCpsRankerAmongFamiliesTopOne | 42.9 | Phenopacket Store dev, cps: ranker, rank among syndrome families, Top-1 % | results/evaluation.json |
| ppDevCpsRankerAmongFamiliesTopTen | 92.1 | Phenopacket Store dev, cps: ranker, rank among syndrome families, Top-10 % | results/evaluation.json |
| ppDevCpsTumourRankerTopOne | 14.6 | Phenopacket Store dev, cps + tumour: ranker, Top-1 % | results/evaluation.json |
| ppDevCpsTumourRankerTopTen | 31.2 | Phenopacket Store dev, cps + tumour: ranker, Top-10 % | results/evaluation.json |
| ppDevCpsTumourCombinedTopOne | 39.6 | Phenopacket Store dev, cps + tumour: combined, Top-1 % | results/evaluation.json |
| ppDevCpsTumourCombinedTopTen | 70.8 | Phenopacket Store dev, cps + tumour: combined, Top-10 % | results/evaluation.json |
| ppDevCpsTumourRankerGeneTopOne | 25.0 | Phenopacket Store dev, cps + tumour: ranker + gene, Top-1 % | results/evaluation.json |
| ppDevCpsTumourRankerGeneTopTen | 72.9 | Phenopacket Store dev, cps + tumour: ranker + gene, Top-10 % | results/evaluation.json |
| ppDevCpsTumourCombinedGeneTopOne | 95.8 | Phenopacket Store dev, cps + tumour: combined + gene, Top-1 % | results/evaluation.json |
| ppDevCpsTumourCombinedGeneTopTen | 100.0 | Phenopacket Store dev, cps + tumour: combined + gene, Top-10 % | results/evaluation.json |
| ppDevCpsTumourAmongSyndromesTopOne | 45.8 | Phenopacket Store dev, cps + tumour: combined, rank among syndromes only, Top-1 % | results/evaluation.json |
| ppDevCpsTumourAmongSyndromesTopTen | 75.0 | Phenopacket Store dev, cps + tumour: combined, rank among syndromes only, Top-10 % | results/evaluation.json |
| ppDevCpsTumourAmongFamiliesTopOne | 81.2 | Phenopacket Store dev, cps + tumour: combined, rank among syndrome families, Top-1 % | results/evaluation.json |
| ppDevCpsTumourAmongFamiliesTopTen | 97.9 | Phenopacket Store dev, cps + tumour: combined, rank among syndrome families, Top-10 % | results/evaluation.json |
| ppDevCpsTumourRankerAmongFamiliesTopOne | 41.7 | Phenopacket Store dev, cps + tumour: ranker, rank among syndrome families, Top-1 % | results/evaluation.json |
| ppDevCpsTumourRankerAmongFamiliesTopTen | 85.4 | Phenopacket Store dev, cps + tumour: ranker, rank among syndrome families, Top-10 % | results/evaluation.json |
| ppDevOtherRankerTopOne | 0.0 | Phenopacket Store dev, other + tumour: ranker, Top-1 % | results/evaluation.json |
| ppDevOtherRankerTopTen | 17.6 | Phenopacket Store dev, other + tumour: ranker, Top-10 % | results/evaluation.json |
| ppDevOtherCombinedTopOne | 11.8 | Phenopacket Store dev, other + tumour: combined, Top-1 % | results/evaluation.json |
| ppDevOtherCombinedTopTen | 11.8 | Phenopacket Store dev, other + tumour: combined, Top-10 % | results/evaluation.json |
| ppDevOtherRankerGeneTopOne | 11.8 | Phenopacket Store dev, other + tumour: ranker + gene, Top-1 % | results/evaluation.json |
| ppDevOtherRankerGeneTopTen | 29.4 | Phenopacket Store dev, other + tumour: ranker + gene, Top-10 % | results/evaluation.json |
| ppDevOtherCombinedGeneTopOne | 100.0 | Phenopacket Store dev, other + tumour: combined + gene, Top-1 % | results/evaluation.json |
| ppDevOtherCombinedGeneTopTen | 100.0 | Phenopacket Store dev, other + tumour: combined + gene, Top-10 % | results/evaluation.json |
| ppHeldTierOneSens | 38.5 | Phenopacket Store held: referral, tier 1 (a criterion), sensitivity, CPS patients | results/evaluation.json |
| ppHeldTierOneSensCI | 8.3 to 65.8 | 95% interval of the above | results/evaluation.json |
| ppHeldTierOneSpec | 96.0 | Phenopacket Store held: referral, tier 1 (a criterion), specificity, other tumour patients | results/evaluation.json |
| ppHeldTierOneSpecCI | 86.8 to 100.0 | 95% interval of the above | results/evaluation.json |
| ppHeldTierBothSens | 58.5 | Phenopacket Store held: referral, tiers 1 and 2, sensitivity, CPS patients | results/evaluation.json |
| ppHeldTierBothSensCI | 33.3 to 82.5 | 95% interval of the above | results/evaluation.json |
| ppHeldTierBothSpec | 95.2 | Phenopacket Store held: referral, tiers 1 and 2, specificity, other tumour patients | results/evaluation.json |
| ppHeldTierBothSpecCI | 85.7 to 100.0 | 95% interval of the above | results/evaluation.json |
| ppHeldPanelTop | 69.2 | Phenopacket Store held: causal gene in the suggested genes (top) | results/evaluation.json |
| ppHeldPanelFamilies | 76.9 | Phenopacket Store held: causal gene in the suggested genes (families) | results/evaluation.json |
| ppHeldCpsRankerTopOne | 26.1 | Phenopacket Store held, cps: ranker, Top-1 % | results/evaluation.json |
| ppHeldCpsRankerTopTen | 52.2 | Phenopacket Store held, cps: ranker, Top-10 % | results/evaluation.json |
| ppHeldCpsCombinedTopOne | 34.8 | Phenopacket Store held, cps: combined, Top-1 % | results/evaluation.json |
| ppHeldCpsCombinedTopTen | 47.8 | Phenopacket Store held, cps: combined, Top-10 % | results/evaluation.json |
| ppHeldCpsRankerGeneTopOne | 39.1 | Phenopacket Store held, cps: ranker + gene, Top-1 % | results/evaluation.json |
| ppHeldCpsRankerGeneTopTen | 78.3 | Phenopacket Store held, cps: ranker + gene, Top-10 % | results/evaluation.json |
| ppHeldCpsCombinedGeneTopOne | 65.2 | Phenopacket Store held, cps: combined + gene, Top-1 % | results/evaluation.json |
| ppHeldCpsCombinedGeneTopTen | 100.0 | Phenopacket Store held, cps: combined + gene, Top-10 % | results/evaluation.json |
| ppHeldCpsAmongSyndromesTopOne | 34.8 | Phenopacket Store held, cps: combined, rank among syndromes only, Top-1 % | results/evaluation.json |
| ppHeldCpsAmongSyndromesTopTen | 78.3 | Phenopacket Store held, cps: combined, rank among syndromes only, Top-10 % | results/evaluation.json |
| ppHeldCpsAmongFamiliesTopOne | 87.0 | Phenopacket Store held, cps: combined, rank among syndrome families, Top-1 % | results/evaluation.json |
| ppHeldCpsAmongFamiliesTopTen | 95.7 | Phenopacket Store held, cps: combined, rank among syndrome families, Top-10 % | results/evaluation.json |
| ppHeldCpsRankerAmongFamiliesTopOne | 65.2 | Phenopacket Store held, cps: ranker, rank among syndrome families, Top-1 % | results/evaluation.json |
| ppHeldCpsRankerAmongFamiliesTopTen | 95.7 | Phenopacket Store held, cps: ranker, rank among syndrome families, Top-10 % | results/evaluation.json |
| ppHeldCpsTumourRankerTopOne | 52.4 | Phenopacket Store held, cps + tumour: ranker, Top-1 % | results/evaluation.json |
| ppHeldCpsTumourRankerTopTen | 66.7 | Phenopacket Store held, cps + tumour: ranker, Top-10 % | results/evaluation.json |
| ppHeldCpsTumourCombinedTopOne | 26.2 | Phenopacket Store held, cps + tumour: combined, Top-1 % | results/evaluation.json |
| ppHeldCpsTumourCombinedTopTen | 66.7 | Phenopacket Store held, cps + tumour: combined, Top-10 % | results/evaluation.json |
| ppHeldCpsTumourRankerGeneTopOne | 59.5 | Phenopacket Store held, cps + tumour: ranker + gene, Top-1 % | results/evaluation.json |
| ppHeldCpsTumourRankerGeneTopTen | 69.0 | Phenopacket Store held, cps + tumour: ranker + gene, Top-10 % | results/evaluation.json |
| ppHeldCpsTumourCombinedGeneTopOne | 66.7 | Phenopacket Store held, cps + tumour: combined + gene, Top-1 % | results/evaluation.json |
| ppHeldCpsTumourCombinedGeneTopTen | 100.0 | Phenopacket Store held, cps + tumour: combined + gene, Top-10 % | results/evaluation.json |
| ppHeldCpsTumourAmongSyndromesTopOne | 52.4 | Phenopacket Store held, cps + tumour: combined, rank among syndromes only, Top-1 % | results/evaluation.json |
| ppHeldCpsTumourAmongSyndromesTopTen | 69.0 | Phenopacket Store held, cps + tumour: combined, rank among syndromes only, Top-10 % | results/evaluation.json |
| ppHeldCpsTumourAmongFamiliesTopOne | 61.9 | Phenopacket Store held, cps + tumour: combined, rank among syndrome families, Top-1 % | results/evaluation.json |
| ppHeldCpsTumourAmongFamiliesTopTen | 71.4 | Phenopacket Store held, cps + tumour: combined, rank among syndrome families, Top-10 % | results/evaluation.json |
| ppHeldCpsTumourRankerAmongFamiliesTopOne | 69.0 | Phenopacket Store held, cps + tumour: ranker, rank among syndrome families, Top-1 % | results/evaluation.json |
| ppHeldCpsTumourRankerAmongFamiliesTopTen | 76.2 | Phenopacket Store held, cps + tumour: ranker, rank among syndrome families, Top-10 % | results/evaluation.json |
| ppHeldOtherRankerTopOne | 18.3 | Phenopacket Store held, other + tumour: ranker, Top-1 % | results/evaluation.json |
| ppHeldOtherRankerTopTen | 23.8 | Phenopacket Store held, other + tumour: ranker, Top-10 % | results/evaluation.json |
| ppHeldOtherCombinedTopOne | 21.4 | Phenopacket Store held, other + tumour: combined, Top-1 % | results/evaluation.json |
| ppHeldOtherCombinedTopTen | 28.6 | Phenopacket Store held, other + tumour: combined, Top-10 % | results/evaluation.json |
| ppHeldOtherRankerGeneTopOne | 23.0 | Phenopacket Store held, other + tumour: ranker + gene, Top-1 % | results/evaluation.json |
| ppHeldOtherRankerGeneTopTen | 32.5 | Phenopacket Store held, other + tumour: ranker + gene, Top-10 % | results/evaluation.json |
| ppHeldOtherCombinedGeneTopOne | 72.2 | Phenopacket Store held, other + tumour: combined + gene, Top-1 % | results/evaluation.json |
| ppHeldOtherCombinedGeneTopTen | 98.4 | Phenopacket Store held, other + tumour: combined + gene, Top-10 % | results/evaluation.json |
| ppSyndromes | 304 | cancer predisposition syndromes (CPS) | results/evaluation.json |
| ppFamilies | 218 | syndrome families | results/evaluation.json |
| ppRandomFamilyTopTen | 4.6 | family Top-10 % of a random order of the families | results/evaluation.json |
| ppDevCpsTumourOnceRanker | 16.7 | Phenopacket dev, CPS + tumour: ranker Top-1 %, each disease once | results/evaluation.json |
| ppDevCpsTumourOnceCombined | 40.7 | the same, combined | results/evaluation.json |
| ppDevCpsTumourLargestName | without Ataxia-Pancytopenia syndrome (10 patients) | Phenopacket dev, CPS + tumour: largest disease | results/evaluation.json |
| ppDevCpsTumourWithoutLargestRanker | 15.8 | ranker Top-1 % without the largest disease | results/evaluation.json |
| ppDevCpsTumourWithoutLargestCombined | 36.8 | combined Top-1 % without the largest disease | results/evaluation.json |
| ppHeldCpsTumourOnceRanker | 50.9 | Phenopacket held, CPS + tumour: ranker Top-1 %, each disease once | results/evaluation.json |
| ppHeldCpsTumourOnceCombined | 38.9 | the same, combined | results/evaluation.json |
| ppHeldCpsTumourLargestName | without Metachondromatosis (10 patients) | Phenopacket held, CPS + tumour: largest disease | results/evaluation.json |
| ppHeldCpsTumourWithoutLargestRanker | 37.5 | ranker Top-1 % without the largest disease | results/evaluation.json |
| ppHeldCpsTumourWithoutLargestCombined | 34.4 | combined Top-1 % without the largest disease | results/evaluation.json |
| ppControlN | 500 | published patients without cancer (control) | results/evaluation.json |
| ppControlReferred | 1 | of those, referred (tiers 1 and 2) | results/evaluation.json |
| ppControlPct | 0.2 | control referred % | results/evaluation.json |
| notesDevSyndrome | 775 | case-report notes, dev: syndrome notes | results/notes_dev_cases.csv |
| notesDevOther | 577 | case-report notes, dev: other tumour notes | results/notes_dev_cases.csv |
| notesDevPapers | 1256 | case-report notes, dev: papers | results/notes_dev_cases.csv |
| notesDevTierOneSens | 58.2 | case-report notes, dev: TierOne sensitivity % | results/notes_dev_cases.csv |
| notesDevTierOneSensCI | 52.4 to 63.4 | case-report notes, dev: TierOne sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevTierOneSpec | 89.8 | case-report notes, dev: TierOne specificity % | results/notes_dev_cases.csv |
| notesDevTierOneSpecCI | 87.2 to 92.2 | case-report notes, dev: TierOne specificity, 95% interval over papers | results/notes_dev_cases.csv |
| notesDevTierBothSens | 64.4 | case-report notes, dev: TierBoth sensitivity % | results/notes_dev_cases.csv |
| notesDevTierBothSensCI | 59.7 to 68.8 | case-report notes, dev: TierBoth sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevTierBothSpec | 85.3 | case-report notes, dev: TierBoth specificity % | results/notes_dev_cases.csv |
| notesDevTierBothSpecCI | 82.2 to 88.3 | case-report notes, dev: TierBoth specificity, 95% interval over papers | results/notes_dev_cases.csv |
| notesDevShareFlagSens | 73.2 | case-report notes, dev: ShareFlag sensitivity % | results/notes_dev_cases.csv |
| notesDevShareFlagSensCI | 67.3 to 78.2 | case-report notes, dev: ShareFlag sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevShareFlagSpec | 33.6 | case-report notes, dev: ShareFlag specificity % | results/notes_dev_cases.csv |
| notesDevShareFlagSpecCI | 29.9 to 37.7 | case-report notes, dev: ShareFlag specificity, 95% interval over papers | results/notes_dev_cases.csv |
| notesDevAucShare | 0.62 | case-report notes, dev: AUC, probability share on syndromes | results/notes_dev_cases.csv |
| notesDevAucYield | 0.67 | case-report notes, dev: AUC, expected yield | results/notes_dev_cases.csv |
| notesDevAucPremm | 0.83 | case-report notes, dev: AUC, PREMM5 (Lynch-family notes) | results/notes_dev_cases.csv |
| notesDevFamWithoutTopOne | 47.2 | case-report notes, dev: family Top-1 %, without the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevFamWithoutTopThree | 68.5 | case-report notes, dev: family Top-3 %, without the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevFamWithoutTopTen | 82.2 | case-report notes, dev: family Top-10 %, without the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevTargetWithoutTopOne | 14.5 | case-report notes, dev: Li-Fraumeni, Lynch and HBOC notes (117): family Top-1 %, without the evidence | results/notes_dev_cases.csv |
| notesDevFamWithTopOne | 48.6 | case-report notes, dev: family Top-1 %, with the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevFamWithTopThree | 70.7 | case-report notes, dev: family Top-3 %, with the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevFamWithTopTen | 83.9 | case-report notes, dev: family Top-10 %, with the tumour-age and pedigree evidence | results/notes_dev_cases.csv |
| notesDevTargetWithTopOne | 29.1 | case-report notes, dev: Li-Fraumeni, Lynch and HBOC notes (117): family Top-1 %, with the evidence | results/notes_dev_cases.csv |
| notesDevTargetN | 117 | case-report notes, dev: Li-Fraumeni, Lynch and HBOC notes | results/notes_dev_cases.csv |
| notesDevNLiFraumeni | 28 | case-report notes, dev: Li-Fraumeni notes | results/notes_dev_cases.csv |
| notesDevNLynch | 46 | case-report notes, dev: Lynch notes | results/notes_dev_cases.csv |
| notesDevNHBOC | 43 | case-report notes, dev: HBOC notes | results/notes_dev_cases.csv |
| notesDevClinicalPct | 16.0 | case-report notes, dev: NF1, tuberous sclerosis and Gorlin notes, % of syndrome notes | results/notes_dev_cases.csv |
| notesDevClinicalN | 124 | case-report notes, dev: NF1, tuberous sclerosis and Gorlin notes | results/notes_dev_cases.csv |
| notesDevClinicalSyndromes | 3 | case-report notes, dev: NF1, tuberous sclerosis and Gorlin notes: syndromes | results/notes_dev_cases.csv |
| notesDevClinicalTierOneSens | 64.5 | case-report notes, dev: NF1, tuberous sclerosis and Gorlin notes: TierOne sensitivity % | results/notes_dev_cases.csv |
| notesDevClinicalTierOneSensCI | 50.0 to 70.6 | case-report notes, dev: NF1, tuberous sclerosis and Gorlin notes: TierOne sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevClinicalTierBothSens | 69.4 | case-report notes, dev: NF1, tuberous sclerosis and Gorlin notes: TierBoth sensitivity % | results/notes_dev_cases.csv |
| notesDevClinicalTierBothSensCI | 68.1 to 70.6 | case-report notes, dev: NF1, tuberous sclerosis and Gorlin notes: TierBoth sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevClinicalFamTopThree | 87.9 | case-report notes, dev: NF1, tuberous sclerosis and Gorlin notes: family Top-3 % | results/notes_dev_cases.csv |
| notesDevNonClinicalN | 651 | case-report notes, dev: syndrome notes without NF1, TSC, Gorlin | results/notes_dev_cases.csv |
| notesDevNonClinicalSyndromes | 33 | case-report notes, dev: syndrome notes without NF1, TSC, Gorlin: syndromes | results/notes_dev_cases.csv |
| notesDevNonClinicalTierOneSens | 57.0 | case-report notes, dev: syndrome notes without NF1, TSC, Gorlin: TierOne sensitivity % | results/notes_dev_cases.csv |
| notesDevNonClinicalTierOneSensCI | 50.6 to 62.9 | case-report notes, dev: syndrome notes without NF1, TSC, Gorlin: TierOne sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevNonClinicalTierBothSens | 63.4 | case-report notes, dev: syndrome notes without NF1, TSC, Gorlin: TierBoth sensitivity % | results/notes_dev_cases.csv |
| notesDevNonClinicalTierBothSensCI | 58.0 to 68.7 | case-report notes, dev: syndrome notes without NF1, TSC, Gorlin: TierBoth sensitivity, 95% interval over syndromes | results/notes_dev_cases.csv |
| notesDevNonClinicalFamTopThree | 67.4 | case-report notes, dev: syndrome notes without NF1, TSC, Gorlin: family Top-3 % | results/notes_dev_cases.csv |
| notesDevCuePct | 54.6 | case-report notes, dev: syndrome notes with a cue % | results/notes_dev_cases.csv |
| notesDevNoCueN | 352 | case-report notes, dev: syndrome notes, NoCue | results/notes_dev_cases.csv |
| notesDevNoCueTierOneSens | 53.4 | case-report notes, dev: tier 1 sensitivity %, NoCue | results/notes_dev_cases.csv |
| notesDevNoCueTierOneSensCI | 45.7 to 60.4 | case-report notes, dev: tier 1 sensitivity, 95% interval, NoCue | results/notes_dev_cases.csv |
| notesDevCueN | 423 | case-report notes, dev: syndrome notes, Cue | results/notes_dev_cases.csv |
| notesDevCueTierOneSens | 62.2 | case-report notes, dev: tier 1 sensitivity %, Cue | results/notes_dev_cases.csv |
| notesDevCueTierOneSensCI | 54.4 to 69.5 | case-report notes, dev: tier 1 sensitivity, 95% interval, Cue | results/notes_dev_cases.csv |
| notesDevPublishedSens | 29.5 | case-report notes, dev: published guideline rules alone: sensitivity % | results/notes_dev_cases.csv |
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
| notesFreshNLiFraumeni | 1 | case-report notes, fresh: Li-Fraumeni notes | results/notes_fresh_cases.csv |
| notesFreshNLynch | 24 | case-report notes, fresh: Lynch notes | results/notes_fresh_cases.csv |
| notesFreshNHBOC | 4 | case-report notes, fresh: HBOC notes | results/notes_fresh_cases.csv |
| notesFreshClinicalPct | 59.4 | case-report notes, fresh: NF1, tuberous sclerosis and Gorlin notes, % of syndrome notes | results/notes_fresh_cases.csv |
| notesFreshClinicalN | 233 | case-report notes, fresh: NF1, tuberous sclerosis and Gorlin notes | results/notes_fresh_cases.csv |
| notesFreshClinicalSyndromes | 3 | case-report notes, fresh: NF1, tuberous sclerosis and Gorlin notes: syndromes | results/notes_fresh_cases.csv |
| notesFreshClinicalTierOneSens | 43.3 | case-report notes, fresh: NF1, tuberous sclerosis and Gorlin notes: TierOne sensitivity % | results/notes_fresh_cases.csv |
| notesFreshClinicalTierOneSensCI | 17.1 to 64.6 | case-report notes, fresh: NF1, tuberous sclerosis and Gorlin notes: TierOne sensitivity, 95% interval over syndromes | results/notes_fresh_cases.csv |
| notesFreshClinicalTierBothSens | 52.4 | case-report notes, fresh: NF1, tuberous sclerosis and Gorlin notes: TierBoth sensitivity % | results/notes_fresh_cases.csv |
| notesFreshClinicalTierBothSensCI | 36.6 to 70.7 | case-report notes, fresh: NF1, tuberous sclerosis and Gorlin notes: TierBoth sensitivity, 95% interval over syndromes | results/notes_fresh_cases.csv |
| notesFreshClinicalFamTopThree | 82.4 | case-report notes, fresh: NF1, tuberous sclerosis and Gorlin notes: family Top-3 % | results/notes_fresh_cases.csv |
| notesFreshNonClinicalN | 159 | case-report notes, fresh: syndrome notes without NF1, TSC, Gorlin | results/notes_fresh_cases.csv |
| notesFreshNonClinicalSyndromes | 24 | case-report notes, fresh: syndrome notes without NF1, TSC, Gorlin: syndromes | results/notes_fresh_cases.csv |
| notesFreshNonClinicalTierOneSens | 61.0 | case-report notes, fresh: syndrome notes without NF1, TSC, Gorlin: TierOne sensitivity % | results/notes_fresh_cases.csv |
| notesFreshNonClinicalTierOneSensCI | 47.5 to 69.6 | case-report notes, fresh: syndrome notes without NF1, TSC, Gorlin: TierOne sensitivity, 95% interval over syndromes | results/notes_fresh_cases.csv |
| notesFreshNonClinicalTierBothSens | 65.4 | case-report notes, fresh: syndrome notes without NF1, TSC, Gorlin: TierBoth sensitivity % | results/notes_fresh_cases.csv |
| notesFreshNonClinicalTierBothSensCI | 52.6 to 72.9 | case-report notes, fresh: syndrome notes without NF1, TSC, Gorlin: TierBoth sensitivity, 95% interval over syndromes | results/notes_fresh_cases.csv |
| notesFreshNonClinicalFamTopThree | 69.8 | case-report notes, fresh: syndrome notes without NF1, TSC, Gorlin: family Top-3 % | results/notes_fresh_cases.csv |
| notesFreshCuePct | 44.4 | case-report notes, fresh: syndrome notes with a cue % | results/notes_fresh_cases.csv |
| notesFreshNoCueN | 218 | case-report notes, fresh: syndrome notes, NoCue | results/notes_fresh_cases.csv |
| notesFreshNoCueTierOneSens | 41.3 | case-report notes, fresh: tier 1 sensitivity %, NoCue | results/notes_fresh_cases.csv |
| notesFreshNoCueTierOneSensCI | 33.1 to 56.0 | case-report notes, fresh: tier 1 sensitivity, 95% interval, NoCue | results/notes_fresh_cases.csv |
| notesFreshCueN | 174 | case-report notes, fresh: syndrome notes, Cue | results/notes_fresh_cases.csv |
| notesFreshCueTierOneSens | 62.1 | case-report notes, fresh: tier 1 sensitivity %, Cue | results/notes_fresh_cases.csv |
| notesFreshCueTierOneSensCI | 43.2 to 74.7 | case-report notes, fresh: tier 1 sensitivity, 95% interval, Cue | results/notes_fresh_cases.csv |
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
| llmDevSens | 59.6 | language model alone, dev notes: sensitivity % | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevSensCI | 55.2 to 63.6 | 95% interval over syndromes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevSpec | 84.2 | language model alone, dev notes: specificity % | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevSpecCI | 81.2 to 87.2 | 95% interval over papers | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevNoCueSens | 53.1 | language model alone, dev notes without a cue: sensitivity % | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevNoCueSensCI | 46.3 to 58.8 | 95% interval over syndromes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevNoCueSpec | 84.2 | language model alone, dev notes: specificity % | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevNoCueSpecCI | 81.2 to 87.2 | 95% interval over papers | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevNotes | 1352 | language model, dev: notes with a parsed reply | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierOneSensDiff | -1.4 | dev: TierOne minus language model, sensitivity points | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierOneSensDiffCI | -7.8 to +4.3 | paired 95% interval over syndromes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierOneSensP | 0.58 | exact McNemar p, syndrome notes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierOneSensOnlySystem | 155 | syndrome notes referred by the system only | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierOneSensOnlyModel | 166 | syndrome notes referred by the language model only | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierOneSpecDiff | +5.5 | dev: TierOne minus language model, specificity points | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierOneSpecDiffCI | +1.9 to +9.2 | paired 95% interval over papers | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierOneSpecP | 0.004 | exact McNemar p, other tumour notes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierBothSensDiff | +4.8 | dev: TierBoth minus language model, sensitivity points | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierBothSensDiffCI | -0.1 to +9.4 | paired 95% interval over syndromes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierBothSensP | 0.04 | exact McNemar p, syndrome notes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierBothSensOnlySystem | 169 | syndrome notes referred by the system only | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierBothSensOnlyModel | 132 | syndrome notes referred by the language model only | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierBothSpecDiff | +1.0 | dev: TierBoth minus language model, specificity points | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierBothSpecDiffCI | -2.8 to +4.7 | paired 95% interval over papers | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevPairTierBothSpecP | 0.66 | exact McNemar p, other tumour notes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevAuc | 0.73 | dev: AUC of the language model's probability | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevSensAtTierOneSpec | 53.1 | dev: model sensitivity % at tier 1's specificity | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevClinicalSens | 62.1 | language model, dev: sensitivity %, clinical syndrome notes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmDevNonClinicalSens | 59.1 | language model, dev: sensitivity %, nonclinical syndrome notes | results/llm_referral/notes_dev_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshSens | 53.1 | language model alone, fresh notes: sensitivity % | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshSensCI | 47.1 to 60.9 | 95% interval over syndromes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshSpec | 83.3 | language model alone, fresh notes: specificity % | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshSpecCI | 81.2 to 85.4 | 95% interval over papers | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshNoCueSens | 50.0 | language model alone, fresh notes without a cue: sensitivity % | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshNoCueSensCI | 44.0 to 60.6 | 95% interval over syndromes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshNoCueSpec | 83.3 | language model alone, fresh notes: specificity % | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshNoCueSpecCI | 81.2 to 85.4 | 95% interval over papers | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshNotes | 1587 | language model, fresh: notes with a parsed reply | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierOneSensDiff | -2.6 | fresh: TierOne minus language model, sensitivity points | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierOneSensDiffCI | -14.3 to +9.5 | paired 95% interval over syndromes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierOneSensP | 0.45 | exact McNemar p, syndrome notes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierOneSensOnlySystem | 67 | syndrome notes referred by the system only | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierOneSensOnlyModel | 77 | syndrome notes referred by the language model only | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierOneSpecDiff | +7.2 | fresh: TierOne minus language model, specificity points | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierOneSpecDiffCI | +4.7 to +9.7 | paired 95% interval over papers | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierOneSpecP | <0.001 | exact McNemar p, other tumour notes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierBothSensDiff | +4.6 | fresh: TierBoth minus language model, sensitivity points | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierBothSensDiffCI | -4.5 to +15.0 | paired 95% interval over syndromes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierBothSensP | 0.13 | exact McNemar p, syndrome notes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierBothSensOnlySystem | 73 | syndrome notes referred by the system only | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierBothSensOnlyModel | 55 | syndrome notes referred by the language model only | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierBothSpecDiff | +3.8 | fresh: TierBoth minus language model, specificity points | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierBothSpecDiffCI | +1.2 to +6.4 | paired 95% interval over papers | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshPairTierBothSpecP | 0.006 | exact McNemar p, other tumour notes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshAuc | 0.68 | fresh: AUC of the language model's probability | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshSensAtTierOneSpec | 48.9 | fresh: model sensitivity % at tier 1's specificity | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshClinicalSens | 50.6 | language model, fresh: sensitivity %, clinical syndrome notes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| llmFreshNonClinicalSens | 56.6 | language model, fresh: sensitivity %, nonclinical syndrome notes | results/llm_referral/notes_fresh_Qwen-Qwen2.5-7B-Instruct.csv |
| yieldGroups | 16 | published cancer-type groups the expected yield is checked against | results/yield_calibration.json |
| yieldSpearman | 0.69 | Spearman correlation, model against published relative yield | results/yield_calibration.json |
| yieldFoldError | 1.15 | median fold error of the relative yield | results/yield_calibration.json |
| imgDevCases | 67 | images, dev: cases | results/images_multicare/report.md |
| imgDevGroups | 107 | images, dev: image groups | results/images_multicare/report.md |
| imgDevTextTopOne | 41.8 | images, dev: true syndrome in the top 1 %, case text alone | results/images_multicare/report.md |
| imgDevTextTopThree | 53.7 | images, dev: true syndrome in the top 3 %, case text alone | results/images_multicare/report.md |
| imgDevTextTopTen | 67.2 | images, dev: true syndrome in the top 10 %, case text alone | results/images_multicare/report.md |
| imgDevWithImagesTopOne | 43.3 | images, dev: true syndrome in the top 1 %, case text + image findings | results/images_multicare/report.md |
| imgDevWithImagesTopThree | 55.2 | images, dev: true syndrome in the top 3 %, case text + image findings | results/images_multicare/report.md |
| imgDevWithImagesTopTen | 68.7 | images, dev: true syndrome in the top 10 %, case text + image findings | results/images_multicare/report.md |
| imgDevMovedUp | 4 | images, dev: cases where images moved the syndrome up | results/images_multicare/report.md |
| imgDevMovedDown | 1 | images, dev: cases where images moved the syndrome down | results/images_multicare/report.md |
| imgDevKindAccepted | 85.0 | images, dev: groups accepted by the kind check % | results/images_multicare/report.md |
| imgDevAllSinglePrecision | 30.6 | images, dev, all: single precision against the captions % | results/images_multicare/report.md |
| imgDevAllSinglePrecisionN | 98 | images, dev, all: single findings | results/images_multicare/report.md |
| imgDevAllConsensusPrecision | 23.4 | images, dev, all: consensus precision against the captions % | results/images_multicare/report.md |
| imgDevAllConsensusPrecisionN | 47 | images, dev, all: consensus findings | results/images_multicare/report.md |
| imgDevScanSinglePrecision | 11.5 | images, dev, scan: single precision against the captions % | results/images_multicare/report.md |
| imgDevScanSinglePrecisionN | 26 | images, dev, scan: single findings | results/images_multicare/report.md |
| imgDevScanConsensusPrecision | 18.8 | images, dev, scan: consensus precision against the captions % | results/images_multicare/report.md |
| imgDevScanConsensusPrecisionN | 16 | images, dev, scan: consensus findings | results/images_multicare/report.md |
| imgDevPathologySinglePrecision | 85.7 | images, dev, pathology: single precision against the captions % | results/images_multicare/report.md |
| imgDevPathologySinglePrecisionN | 21 | images, dev, pathology: single findings | results/images_multicare/report.md |
| imgDevPathologyConsensusPrecision | 66.7 | images, dev, pathology: consensus precision against the captions % | results/images_multicare/report.md |
| imgDevPathologyConsensusPrecisionN | 6 | images, dev, pathology: consensus findings | results/images_multicare/report.md |
| imgDevSkinSinglePrecision | 20.9 | images, dev, skin: single precision against the captions % | results/images_multicare/report.md |
| imgDevSkinSinglePrecisionN | 43 | images, dev, skin: single findings | results/images_multicare/report.md |
| imgDevSkinConsensusPrecision | 21.1 | images, dev, skin: consensus precision against the captions % | results/images_multicare/report.md |
| imgDevSkinConsensusPrecisionN | 19 | images, dev, skin: consensus findings | results/images_multicare/report.md |
| imgTestCases | 79 | images, test: cases | results/images_multicare_test/report.md |
| imgTestGroups | 126 | images, test: image groups | results/images_multicare_test/report.md |
| imgTestTextTopOne | 43.0 | images, test: true syndrome in the top 1 %, case text alone | results/images_multicare_test/report.md |
| imgTestTextTopThree | 59.5 | images, test: true syndrome in the top 3 %, case text alone | results/images_multicare_test/report.md |
| imgTestTextTopTen | 70.9 | images, test: true syndrome in the top 10 %, case text alone | results/images_multicare_test/report.md |
| imgTestWithImagesTopOne | 44.3 | images, test: true syndrome in the top 1 %, case text + image findings | results/images_multicare_test/report.md |
| imgTestWithImagesTopThree | 58.2 | images, test: true syndrome in the top 3 %, case text + image findings | results/images_multicare_test/report.md |
| imgTestWithImagesTopTen | 72.2 | images, test: true syndrome in the top 10 %, case text + image findings | results/images_multicare_test/report.md |
| imgTestMovedUp | 7 | images, test: cases where images moved the syndrome up | results/images_multicare_test/report.md |
| imgTestMovedDown | 4 | images, test: cases where images moved the syndrome down | results/images_multicare_test/report.md |
| imgTestKindAccepted | 83.3 | images, test: groups accepted by the kind check % | results/images_multicare_test/report.md |
| imgTestAllSinglePrecision | 15.8 | images, test, all: single precision against the captions % | results/images_multicare_test/report.md |
| imgTestAllSinglePrecisionN | 101 | images, test, all: single findings | results/images_multicare_test/report.md |
| imgTestAllConsensusPrecision | 19.0 | images, test, all: consensus precision against the captions % | results/images_multicare_test/report.md |
| imgTestAllConsensusPrecisionN | 58 | images, test, all: consensus findings | results/images_multicare_test/report.md |
| imgTestScanSinglePrecision | 4.2 | images, test, scan: single precision against the captions % | results/images_multicare_test/report.md |
| imgTestScanSinglePrecisionN | 48 | images, test, scan: single findings | results/images_multicare_test/report.md |
| imgTestScanConsensusPrecision | 4.0 | images, test, scan: consensus precision against the captions % | results/images_multicare_test/report.md |
| imgTestScanConsensusPrecisionN | 25 | images, test, scan: consensus findings | results/images_multicare_test/report.md |
| imgTestPathologySinglePrecision | 71.4 | images, test, pathology: single precision against the captions % | results/images_multicare_test/report.md |
| imgTestPathologySinglePrecisionN | 7 | images, test, pathology: single findings | results/images_multicare_test/report.md |
| imgTestPathologyConsensusPrecision | 50.0 | images, test, pathology: consensus precision against the captions % | results/images_multicare_test/report.md |
| imgTestPathologyConsensusPrecisionN | 4 | images, test, pathology: consensus findings | results/images_multicare_test/report.md |
| imgTestSkinSinglePrecision | 47.4 | images, test, skin: single precision against the captions % | results/images_multicare_test/report.md |
| imgTestSkinSinglePrecisionN | 19 | images, test, skin: single findings | results/images_multicare_test/report.md |
| imgTestSkinConsensusPrecision | 61.5 | images, test, skin: consensus precision against the captions % | results/images_multicare_test/report.md |
| imgTestSkinConsensusPrecisionN | 13 | images, test, skin: consensus findings | results/images_multicare_test/report.md |
| imgAllCases | 146 | images, all: cases | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllGroups | 233 | images, all: image groups | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllTextTopOne | 42.5 | images, all: true syndrome in the top 1 %, case text alone | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllTextTopThree | 56.8 | images, all: true syndrome in the top 3 %, case text alone | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllTextTopTen | 69.2 | images, all: true syndrome in the top 10 %, case text alone | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllWithImagesTopOne | 43.8 | images, all: true syndrome in the top 1 %, case text + image findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllWithImagesTopThree | 56.8 | images, all: true syndrome in the top 3 %, case text + image findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllWithImagesTopTen | 70.5 | images, all: true syndrome in the top 10 %, case text + image findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllMovedUp | 11 | images, all: cases where images moved the syndrome up | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllMovedDown | 5 | images, all: cases where images moved the syndrome down | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllKindAccepted | 84.1 | images, all: groups accepted by the kind check % | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllAllSinglePrecision | 23.1 | images, all, all: single precision against the captions % | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllAllSinglePrecisionN | 199 | images, all, all: single findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllAllConsensusPrecision | 21.0 | images, all, all: consensus precision against the captions % | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllAllConsensusPrecisionN | 105 | images, all, all: consensus findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllScanSinglePrecision | 6.8 | images, all, scan: single precision against the captions % | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllScanSinglePrecisionN | 74 | images, all, scan: single findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllScanConsensusPrecision | 9.8 | images, all, scan: consensus precision against the captions % | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllScanConsensusPrecisionN | 41 | images, all, scan: consensus findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllPathologySinglePrecision | 82.1 | images, all, pathology: single precision against the captions % | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllPathologySinglePrecisionN | 28 | images, all, pathology: single findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllPathologyConsensusPrecision | 60.0 | images, all, pathology: consensus precision against the captions % | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllPathologyConsensusPrecisionN | 10 | images, all, pathology: consensus findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllSkinSinglePrecision | 29.0 | images, all, skin: single precision against the captions % | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllSkinSinglePrecisionN | 62 | images, all, skin: single findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllSkinConsensusPrecision | 37.5 | images, all, skin: consensus precision against the captions % | results/images_multicare/report.md + results/images_multicare_test/report.md |
| imgAllSkinConsensusPrecisionN | 32 | images, all, skin: consensus findings | results/images_multicare/report.md + results/images_multicare_test/report.md |
| revAucSystem | 0.75 | fresh: AUC of the system (criterion first, then share) | results/review.json |
| revAucModel | 0.68 | fresh: AUC of the language model's probability | results/review.json |
| revAucDiff | +0.07 | fresh: AUC difference, system minus model | results/review.json |
| revAucDiffCI | +0.01 to +0.14 | paired 95% interval | results/review.json |
| revModelSensAtTierOneSpec | 48.9 | model sensitivity % at tier 1's specificity | results/review.json |
| revTierOneMinusModelCI | -10.4 to +16.0 | tier 1 minus model at matched specificity, 95% interval | results/review.json |
| revModelSensAtTierBothSpec | 50.9 | model sensitivity % at tiers 1+2 specificity | results/review.json |
| revSystemSensAtModelSpec | 59.7 | system sensitivity % at the model's specificity | results/review.json |
| revSystemMinusModelCI | -1.5 to +17.2 | system minus model at the model's specificity, 95% interval | results/review.json |
| revFalseTierOne | 113 | fresh: other tumour reports meeting a criterion | results/review.json |
| revFalseTumour | 58 | of those, by tumour_rules | results/review.json |
| revFalsePatient | 69 | of those, by patient_rules | results/review.json |
| revFalseFamily | 3 | of those, by family_rules | results/review.json |
| revFalseMarkers | 0 | of those, by markers | results/review.json |
| revCurrentTierOneSens | 55.4 | fresh rescored, current code: tier 1 sensitivity % | results/review.json |
| revCurrentTierOneSpec | 90.4 | fresh rescored, current code: tier 1 specificity % | results/review.json |
| revDroppedTierOneSens | 47.7 | fresh rescored, masked sentences dropped: tier 1 sensitivity % | results/review.json |
| revDroppedTierOneSpec | 90.4 | fresh rescored, masked sentences dropped: tier 1 specificity % | results/review.json |
| revTargetFirstWith | 62 | other tumour reports with Li-Fraumeni, Lynch or HBOC first, with the terms | results/review.json |
| revTargetFirstWithout | 36 | the same, without the terms | results/review.json |
| revMissedNoRelative | 132 | unflagged syndrome reports without a scorable relative | results/review.json |
| revScreenRelative | 2 | of those, a relative with a tumour named in the note (screen) | results/review.json |
| revScreenDenied | 18 | of those, a family history denied | results/review.json |

## onetime

|  | dev | fresh |
|---|---|---|
| syndrome / other tumour notes | 775 / 577 | 392 / 1195 |
| tier 1 (refer): sensitivity / specificity % | 58.2 / 89.8 | 50.5 / 90.5 |
| tiers 1 and 2: sensitivity / specificity % | 64.4 / 85.3 | 57.7 / 87.1 |
| tier 1 sensitivity, notes without / with a cue % | 53.4 / 62.2 | 41.3 / 62.1 |
| earlier share flag (superseded): sensitivity / specificity % | 73.2 / 33.6 | 76.5 / 35.5 |
| AUC: probability share / expected yield / PREMM5 | 0.62 / 0.67 / 0.83 | 0.65 / 0.68 / 0.90 |
| family Top-1 / Top-3 %, without → with the tumour-age and pedigree evidence | 47.2 → 48.6 / 68.5 → 70.7 | 61.0 → 64.5 / 74.5 → 77.3 |
| Li-Fraumeni, Lynch and HBOC notes: family Top-1 % | 14.5 → 29.1 (n = 117) | 13.8 → 58.6 (n = 29) |
| language model alone: sensitivity / specificity % | 59.6 / 84.2 | 53.1 / 83.3 |

## heldout

| method | CPS, tumour reported | CPS, no tumour yet | other tumour patients |
|---|---|---|---|
| ranker | 52.4 / 66.7 | 26.1 / 52.2 | 18.3 / 23.8 |
| combined | 26.2 / 66.7 | 34.8 / 47.8 | 21.4 / 28.6 |
| combined, rank among CPS only | 52.4 / 69.0 | 34.8 / 78.3 | – |
| combined, rank among syndrome families | 61.9 / 71.4 | 87.0 / 95.7 | – |
| ranker + gene | 59.5 / 69.0 | 39.1 / 78.3 | 23.0 / 32.5 |
| combined + gene | 66.7 / 100.0 | 65.2 / 100.0 | 72.2 / 98.4 |

## heldout-referral

| held-out measure | value |
|---|---|
| referral, tier 1 (a criterion): sensitivity, CPS patients | 38.5% (8.3 to 65.8) |
| referral, tier 1: specificity, other tumour patients | 96.0% (86.8 to 100.0) |
| referral, tiers 1 and 2: sensitivity, CPS patients | 58.5% (33.3 to 82.5) |
| referral, tiers 1 and 2: specificity, other tumour patients | 95.2% (85.7 to 100.0) |
| published patients without cancer referred (control) | 0.2% (1 of 500) |
| causal gene among suggested genes, top 10 only | 69.2% |
| causal gene among suggested genes, with syndrome families | 76.9% (dev 93.7%) |

## ranking-drop

| held-out CPS, tumour reported: Top-1 % | ranker | combined |
|---|---|---|
| all patients | 52.4 | 26.2 |
| each disease counted once | 50.9 | 38.9 |
| without Metachondromatosis (10 patients) | 37.5 | 34.4 |
| dev, all patients | 14.6 | 39.6 |

## yield-calibration

| cancer type | cohort | published % | published relative | model relative |
|---|---|---|---|---|
| ovarian | INTERCEPT | 20.6 | 1.55 | 2.23 |
| pancreatic | INTERCEPT | 15.9 | 1.20 | 1.00 |
| colorectal | INTERCEPT | 15.3 | 1.15 | 1.16 |
| lung | INTERCEPT | 14.7 | 1.11 | 0.99 |
| cholangiocarcinoma | INTERCEPT | 14.5 | 1.09 | 1.00 |
| bladder | INTERCEPT | 14.2 | 1.07 | 1.00 |
| prostate | INTERCEPT | 13.7 | 1.03 | 0.99 |
| endometrial | INTERCEPT | 13.3 | 1.00 | 1.19 |
| melanoma | INTERCEPT | 7.3 | 0.55 | 1.00 |
| ovarian | Tempus | 13.8 | 1.88 | 2.23 |
| breast | Tempus | 10.8 | 1.47 | 1.65 |
| bladder | Tempus | 6.6 | 0.91 | 1.00 |
| lung | Tempus | 5.8 | 0.80 | 0.99 |
| solid tumours outside the CNS | Zhang | 16.7 | 1.96 | 1.52 |
| CNS tumours | Zhang | 8.6 | 1.01 | 1.13 |
| leukaemia | Zhang | 4.4 | 0.52 | 0.72 |

Spearman correlation of the relative yields 0.69 over 16 groups; median fold error 1.15.

## tp53

| carriers | n | Top-1 % | Top-3 % | Top-10 % | referred % | Chompret met % |
|---|---|---|---|---|---|---|
| all carriers | 890 | 16.0 → 26.0 | 25.4 → 41.0 | 81.1 → 86.2 | 66.0 | 25.1 |
| probands | 628 | 17.8 → 25.3 | 24.5 → 37.9 | 79.6 → 82.5 | 64.3 | 22.3 |
| one tumour | 604 | 16.7 → 22.8 | 24.3 → 36.6 | 81.3 → 86.6 | 60.3 | 21.9 |
| two or more tumours | 286 | 14.3 → 32.5 | 27.6 → 50.3 | 80.8 → 85.3 | 78.0 | 31.8 |
| first tumour before 18 | 301 | 36.5 → 46.2 | 50.5 → 65.1 | 79.7 → 85.7 | 74.8 | 38.2 |
| with relatives' cancers | 426 | 17.1 → 35.9 | 30.8 → 59.4 | 86.4 → 94.1 | 73.9 | 52.3 |
