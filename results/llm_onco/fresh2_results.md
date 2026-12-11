# fresh2: held-out Part 4 results

fresh2 is held out from the design of the checks: held-out patients 7-9 of each cancer predisposition syndrome plus the
first ranker-development patient of each, with the app's examples left out (`scripts/llm_part4_onco.py --set fresh2`;
20 patients, 14 syndromes, no overlap with dev or fresh). The model sentences were written once on Sol (prompt v3) and
labelled S (supported by the cited evidence) or U by team members, blind to the checks' decisions
(`labels/fresh2_qwen_main.csv`, `labels/fresh2_phi_main.csv`). The checks were not changed after the labels were seen.

    python scripts/score_part4_labels.py results/llm_onco/fresh2_Qwen-Qwen2.5-7B-Instruct_v3_recheck.jsonl results/llm_onco/labels/fresh2_qwen_main.csv
    python scripts/score_part4_labels.py results/llm_onco/fresh2_microsoft-Phi-3.5-mini-instruct_v3_recheck.jsonl results/llm_onco/labels/fresh2_phi_main.csv

| Model | Sentences | Unsupported as written | Shown | Shown unsupported (95% upper bound) | Unsupported caught | Supported removed |
|---|---|---|---|---|---|---|
| Qwen2.5-7B-Instruct | 294 | 9 (3.1%) | 279 | 0 (≤ 1.1%) | 9 / 9 | 6 |
| Phi-3.5-mini-instruct | 242 | 59 (24.4%) | 176 | 1 (0.6%, ≤ 2.7%) | 58 / 59 | 8 |

The numbers are the same with the checks as run and with the current checks (`*_recheck.jsonl`).

The one unsupported Phi sentence shown: "The patient record does not mention labial or oral melanotic macules, which
Peutz-Jeghers syndrome shows in ~93% of cases [K6]"; K6 is about oral melanotic macules only.

Agreement between labellers: fresh set (`labels/`), Qwen kappa 1.00 on 50 sentences and Phi kappa 0.53 on 212
(`phi_agreement.md`); fresh2, Qwen: 286 of 294 sentences (97.3%), kappa 0.62 (`fresh2_qwen_agreement.md`). With the
second labeller's labels as the reference, 4 of the 279 Qwen sentences shown are unsupported (1.4%, ≤ 3.3%), three of
them incomplete rather than wrong. fresh2 Phi has one labeller.
