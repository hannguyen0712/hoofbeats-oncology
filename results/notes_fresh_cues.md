# Notes that already reveal the diagnosis (notes_fresh_cases.csv)

44.4% of 392 syndrome notes and 1.5% of 1195 other tumour notes have a cue: syndrome abbreviation or eponym 108, genetic test result 76, inheritance wording 52. Saved results split by cue; nothing is scored again. Intervals: 95% bootstrap over syndromes.

| syndrome notes | notes | tier 1 % (95% CI) | tiers 1 and 2 % (95% CI) | family Top-1 % | family Top-3 % |
|---|---|---|---|---|---|
| no cue | 218 | 41.3 (33.1 to 56.0) | 49.5 (41.7 to 62.0) | 61.5 | 73.4 |
| a cue | 174 | 62.1 (43.2 to 74.7) | 67.8 (51.3 to 78.7) | 68.4 | 82.2 |
| all | 392 | 50.5 (37.7 to 64.7) | 57.7 (47.0 to 69.6) | 64.5 | 77.3 |

Within a syndrome, notes with a cue reach tier 1 +17.3 points more often (weighted by the notes in each syndrome with and without one). The reader takes no findings from these words, so the gap is spectrum, not leakage: a note that already names the diagnosis describes it more fully. The no-cue row is the better estimate for an undiagnosed patient; specificity is unchanged (90.5% tier 1, 87.1% tiers 1 and 2).
