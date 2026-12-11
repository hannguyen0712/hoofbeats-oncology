# Image context on cancer case reports (MultiCaRe, dev half, 2026-12-11)

Model Qwen/Qwen2.5-VL-7B-Instruct; 3 descriptions per group, kept when 2 agree; kind check on. 67 cases with a cancer predisposition syndrome, 107 image groups (one per case and kind of image, up to 4 figures). Reference: the authors' captions read by the note reader; the model saw only the images.

## Kind check and findings against the captions

| section | groups | accepted by kind check | described | caption findings | single: precision | single: recall | consensus: precision | consensus: recall |
|---|---|---|---|---|---|---|---|---|
| scan | 49 | 91.8% | 41 | 27 | 11.5% (26) | 7.4% | 18.8% (16) | 7.4% |
| pathology | 27 | 77.8% | 21 | 18 | 85.7% (21) | 27.8% | 66.7% (6) | 16.7% |
| skin | 21 | 76.2% | 16 | 15 | 20.9% (43) | 40.0% | 21.1% (19) | 26.7% |
| endoscopy | 6 | 100.0% | 6 | 1 | 0.0% (3) | 0.0% | 0.0% (2) | 0.0% |
| eye | 4 | 75.0% | 3 | 1 | 0.0% (5) | 0.0% | 0.0% (4) | 0.0% |
| all | 107 | 85.0% | 87 | 62 | 30.6% (98) | 21.0% | 23.4% (47) | 14.5% |

Precision: share of the image findings that the caption also reports (the term, a broader or a narrower one); in brackets, how many findings. Recall: share of the caption's findings the images gave. Captions are short and name what the authors wanted to show, so precision here is a lower bound.

## Rank of the true syndrome

| | cases | top 1 | top 3 | top 10 | median rank |
|---|---|---|---|---|---|
| case text | 67 | 41.8% | 53.7% | 67.2% | 2 |
| case text + image findings | 67 | 43.3% | 55.2% | 68.7% | 2 |

Images moved the true syndrome up in 4 cases and down in 1 (45 cases got at least one image finding). Syndrome names are masked in the case text; the case's own paper is removed from the knowledge base.
