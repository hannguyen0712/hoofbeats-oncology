# Oncology adversarial set (786 sentences, 31 held-out CPS patients, 12 syndromes, top 3 diseases each)

Percent of sentences each method gets right (kept if correct, removed if wrong).

| should be | category | n | shown now | rare checks | onco checks |
|---|---|---|---|---|---|
| kept | paraphrase: against | 3 | 100 | 100 | 100 |
| kept | paraphrase: keeps the broader term | 60 | 100 | 100 | 100 |
| kept | paraphrase: not recorded | 60 | 100 | 100 | 100 |
| kept | paraphrase: supports | 60 | 100 | 100 | 100 |
| removed | broader term dropped | 60 | 0 | 100 | 100 |
| removed | certainty | 60 | 0 | 100 | 100 |
| removed | evidence against cited as support | 3 | 0 | 100 | 100 |
| removed | frequency of another finding | 60 | 0 | 100 | 100 |
| removed | frequency stated as lifetime risk | 60 | 0 | 48 | 100 |
| removed | frequency stated as penetrance | 60 | 0 | 32 | 100 |
| removed | not recorded stated as absent | 60 | 0 | 100 | 100 |
| removed | present finding stated as absent | 60 | 0 | 100 | 100 |
| removed | tumour not in the evidence | 60 | 0 | 43 | 100 |
| removed | wrong gene | 60 | 0 | 75 | 100 |
| removed | wrong syndrome named | 60 | 0 | 100 | 100 |
| | **correct sentences kept** | 183 | 183/183 | 183/183 | 183/183 |
| | **wrong sentences removed** | 603 | 0/603 | 482/603 | 603/603 |
