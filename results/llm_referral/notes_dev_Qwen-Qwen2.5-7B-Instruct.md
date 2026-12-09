# Language model alone: germline referral on the dev notes (2026-12-09)

Qwen/Qwen2.5-7B-Instruct, prompt in scripts/llm_referral_onco.py, temperature from the server's generation config. 1352 notes, 1352 replies parsed. Masked names: drop (sentences with a masked name dropped; median 0 per syndrome note). 147 s. Intervals: 95% bootstrap over syndromes (sensitivity) and papers (specificity).

| referral | sensitivity % (95% CI) | specificity % (95% CI) |
|---|---|---|
| Qwen/Qwen2.5-7B-Instruct alone (all notes) | 59.6 (55.2 to 63.6) | 84.2 (81.2 to 87.2) |
| tier 1, same notes (all notes) | 55.7 (49.1 to 61.5) | 89.8 (87.2 to 92.2) |
| tiers 1 and 2, same notes (all notes) | 63.0 (57.9 to 67.4) | 85.3 (82.2 to 88.3) |
| Qwen/Qwen2.5-7B-Instruct alone (syndrome notes without a cue, all other notes) | 53.1 (46.3 to 58.8) | 84.2 (81.2 to 87.2) |
| tier 1, same notes (syndrome notes without a cue, all other notes) | 51.7 (43.3 to 59.5) | 89.8 (87.2 to 92.2) |
| tiers 1 and 2, same notes (syndrome notes without a cue, all other notes) | 57.1 (50.6 to 63.4) | 85.3 (82.2 to 88.3) |

AUC of the model's probability: 0.73. The model may have read these published case reports in training, which favours it.
