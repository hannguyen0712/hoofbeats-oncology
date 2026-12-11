# Image context on cancer case reports (MultiCaRe, test half, 2026-12-11)

Model Qwen/Qwen2.5-VL-7B-Instruct; 3 descriptions per group, kept when 2 agree; kind check on. 79 cases with a cancer predisposition syndrome, 126 image groups (one per case and kind of image, up to 4 figures). Reference: the authors' captions read by the note reader; the model saw only the images.

## Kind check and findings against the captions

| section | groups | accepted by kind check | described | caption findings | single: precision | single: recall | consensus: precision | consensus: recall |
|---|---|---|---|---|---|---|---|---|
| scan | 52 | 94.2% | 47 | 31 | 4.2% (48) | 6.5% | 4.0% (25) | 3.2% |
| pathology | 38 | 78.9% | 28 | 30 | 71.4% (7) | 23.3% | 50.0% (4) | 10.0% |
| skin | 24 | 58.3% | 14 | 15 | 47.4% (19) | 26.7% | 61.5% (13) | 26.7% |
| endoscopy | 9 | 100.0% | 9 | 3 | 0.0% (24) | 0.0% | 0.0% (15) | 0.0% |
| eye | 3 | 100.0% | 3 | 1 | 0.0% (3) | 0.0% | 0.0% (1) | 0.0% |
| all | 126 | 83.3% | 101 | 80 | 15.8% (101) | 16.2% | 19.0% (58) | 10.0% |

Precision: share of the image findings that the caption also reports (the term, a broader or a narrower one); in brackets, how many findings. Recall: share of the caption's findings the images gave. Captions are short and name what the authors wanted to show, so precision here is a lower bound.

## Rank of the true syndrome

| | cases | top 1 | top 3 | top 10 | median rank |
|---|---|---|---|---|---|
| case text | 79 | 43.0% | 59.5% | 70.9% | 2 |
| case text + image findings | 79 | 44.3% | 58.2% | 72.2% | 2 |

Images moved the true syndrome up in 7 cases and down in 4 (51 cases got at least one image finding). Syndrome names are masked in the case text; the case's own paper is removed from the knowledge base.
