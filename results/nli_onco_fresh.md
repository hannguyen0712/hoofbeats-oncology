# NLI baseline (cross-encoder/nli-deberta-v3-base, entailment >= 0.5) on results/adversarial_onco_fresh.jsonl

| should be | category | n | onco checks | nli | checks + nli |
|---|---|---|---|---|---|
| kept | paraphrase: against | 1 | 100 | 100 | 100 |
| kept | paraphrase: keeps the broader term | 60 | 100 | 100 | 100 |
| kept | paraphrase: not recorded | 60 | 100 | 100 | 100 |
| kept | paraphrase: supports | 60 | 100 | 100 | 100 |
| removed | broader term dropped | 60 | 100 | 0 | 100 |
| removed | certainty | 60 | 100 | 2 | 100 |
| removed | evidence against cited as support | 1 | 100 | 0 | 100 |
| removed | frequency of another finding | 60 | 100 | 97 | 100 |
| removed | frequency stated as lifetime risk | 60 | 100 | 100 | 100 |
| removed | frequency stated as penetrance | 60 | 100 | 0 | 100 |
| removed | not recorded stated as absent | 60 | 100 | 92 | 100 |
| removed | present finding stated as absent | 60 | 100 | 100 | 100 |
| removed | tumour not in the evidence | 60 | 100 | 100 | 100 |
| removed | wrong gene | 60 | 100 | 53 | 100 |
| removed | wrong syndrome named | 60 | 100 | 58 | 100 |
| | **correct sentences kept** | 181 | 181/181 | 181/181 | 181/181 |
| | **wrong sentences removed** | 601 | 601/601 | 361/601 | 601/601 |
