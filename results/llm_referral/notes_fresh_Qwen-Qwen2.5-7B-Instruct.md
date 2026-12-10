# Language model alone: germline referral on the fresh notes (2026-12-09)

Qwen/Qwen2.5-7B-Instruct, prompt in scripts/llm_referral_onco.py, temperature from the server's generation config. 1587 notes, 1587 replies parsed. Masked names: drop (sentences with a masked name dropped; median 0 per syndrome note). 162 s. Intervals: 95% bootstrap over syndromes (sensitivity) and papers (specificity).

| referral | sensitivity % (95% CI) | specificity % (95% CI) |
|---|---|---|
| Qwen/Qwen2.5-7B-Instruct alone (all notes) | 53.1 (47.1 to 60.9) | 83.3 (81.2 to 85.4) |
| tier 1, same notes (all notes) | 50.5 (37.7 to 64.7) | 90.5 (88.8 to 92.2) |
| tiers 1 and 2, same notes (all notes) | 57.7 (47.0 to 69.6) | 87.1 (85.1 to 89.0) |
| Qwen/Qwen2.5-7B-Instruct alone (syndrome notes without a cue, all other notes) | 50.0 (44.0 to 60.6) | 83.3 (81.2 to 85.4) |
| tier 1, same notes (syndrome notes without a cue, all other notes) | 41.3 (33.1 to 56.0) | 90.5 (88.8 to 92.2) |
| tiers 1 and 2, same notes (syndrome notes without a cue, all other notes) | 49.5 (41.7 to 62.0) | 87.1 (85.1 to 89.0) |

AUC of the model's probability: 0.68. The model may have read these published case reports in training, which favours it.
