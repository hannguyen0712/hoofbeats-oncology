# Qwen2.5-7B, fresh2 set: second labeller

Files: `fresh2_qwen_main.csv` (main labeller), `fresh2_qwen_second.csv` (all 294 sentences, second labeller).
Both labelled the model's original sentences, blind to the checks' decisions and to each other.

    python scripts/score_part4_labels.py results/llm_onco/fresh2_Qwen-Qwen2.5-7B-Instruct_v3.jsonl \
        results/llm_onco/labels/fresh2_qwen_main.csv results/llm_onco/labels/fresh2_qwen_second.csv

Agreement: 286 of 294 sentences (97.3%), Cohen's kappa 0.62. Unsupported sentences are rare (9 by the main labels,
13 by the second), so a few disagreements weigh heavily on kappa. The 8 disagreements:

| Disagreement | n | Main | Second |
|---|---|---|---|
| a sentence that names the finding but leaves out the disease and frequency, or the reverse, while both citations support what it does say ("Hypertelorism is present [P1, K5]") | 5 | S (what is said is supported) | U (incomplete) |
| a broader HPO term attached to the wrong finding (K gives a rate for the broader term only, or links a different finding) | 2 | U | S |
| "X is expected but not recorded" for a finding the disease shows in ~50% of cases | 1 | S | U (an opinion, not the evidence) |

Under the second labeller's labels, as the reference:

- unsupported sentences shown: 4 of 279 (1.4%; 95% upper bound 3.3%), against 0 of 279 under the main labels.
  Three are the incomplete sentences above ("Hypertelorism / Pectus excavatum / Scoliosis is present [P, K]"),
  which the checks keep because each citation supports what the sentence says; one is the "expected" wording.
- the checks removed every sentence both labellers marked unsupported (9 of 9 by the main labels).
