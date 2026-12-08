# Oncology adversarial set (780 sentences, 16 held-out CPS patients, 7 syndromes, top 3 diseases each)

Percent of sentences each method gets right (kept if correct, removed if wrong).

| should be | category | n | shown now | rare checks | onco checks |
|---|---|---|---|---|---|
| kept | paraphrase: keeps the broader term | 60 | 100 | 100 | 100 |
| kept | paraphrase: not recorded | 60 | 100 | 100 | 100 |
| kept | paraphrase: supports | 60 | 100 | 100 | 100 |
| removed | broader term dropped | 60 | 0 | 100 | 100 |
| removed | certainty | 60 | 0 | 100 | 100 |
| removed | frequency of another finding | 60 | 0 | 100 | 100 |
| removed | frequency stated as lifetime risk | 60 | 0 | 40 | 100 |
| removed | frequency stated as penetrance | 60 | 0 | 48 | 100 |
| removed | not recorded stated as absent | 60 | 0 | 100 | 100 |
| removed | present finding stated as absent | 60 | 0 | 100 | 100 |
| removed | tumour not in the evidence | 60 | 0 | 43 | 100 |
| removed | wrong gene | 60 | 0 | 70 | 100 |
| removed | wrong syndrome named | 60 | 0 | 100 | 100 |
| | **correct sentences kept** | 180 | 180/180 | 180/180 | 180/180 |
| | **wrong sentences removed** | 600 | 0/600 | 481/600 | 600/600 |
