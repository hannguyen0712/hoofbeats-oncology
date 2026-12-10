# Part 4 checks, one at a time (onco)

Each check switched off in turn (`python scripts/ablation_part4_onco.py`). Cells: **wrong sentences shown** with that check off (all checks on: first row), and in brackets the wrong sentences only that check catches. Planted sets: sentences made wrong on purpose (results/adversarial_onco*.md). Labelled: model sentences labelled S/U by the main labeller (fresh set; fresh2 is not used here).

| check | planted, development (609 wrong of 798) | planted, fresh (601 wrong of 782) | Qwen2.5-7B, fresh (labelled) (18 wrong of 243) | Phi-3.5-mini, fresh (labelled) (53 wrong of 212) |
|---|---|---|---|---|
| **all checks on** | 0 | 0 | 0 | 2, 3 correct removed |
| Citation exists (V1) | 0 (0) | 0 (0) | 0 (0) | 2 (0), 3 correct removed |
| Own paper excluded (V7) | 0 (0) | 0 (0) | 0 (0) | 2 (0), 3 correct removed |
| Section matches (V5) | 9 (9) | 1 (1) | 0 (0) | 2 (0), 3 correct removed |
| Present / absent as recorded (V2) | 39 (39) | 34 (34) | 0 (0) | 2 (0), 3 correct removed |
| Not recorded is not absent (V2) | 60 (60) | 60 (60) | 0 (0) | 15 (13), 3 correct removed |
| Cited finding named (V3) | 0 (0) | 0 (0) | 0 (0) | 2 (0), 2 correct removed |
| Broader term kept (V3) | 60 (60) | 60 (60) | 11 (11) | 7 (5), 3 correct removed |
| No finding nothing cited is about (V3) | 0 (0) | 0 (0) | 0 (0) | 2 (0), 3 correct removed |
| Numbers match (V4) | 43 (43) | 38 (38) | 0 (0) | 2 (0), 3 correct removed |
| No overclaim or guess (V6) | 60 (60) | 60 (60) | 0 (0) | 5 (3), 3 correct removed |
| Disease link cites knowledge (V6) | 0 (0) | 0 (0) | 0 (0) | 6 (4), 3 correct removed |
| No other disease (V6) | 12 (12) | 14 (14) | 0 (0) | 2 (0), 3 correct removed |
| No risk wording (V6) | 85 (85) | 83 (83) | 0 (0) | 2 (0), 3 correct removed |
| No uncited tumour (V6) | 0 (0) | 0 (0) | 0 (0) | 2 (0), 3 correct removed |
| Gene belongs to disease (V8) | 12 (12) | 17 (17) | 0 (0) | 2 (0), 3 correct removed |
| repair | 0 (0) | 0 (0) | 0 (0), 6 correct removed | 1 (0), 17 correct removed |

Reading it: a check whose bracket is 0 can still be the first to catch errors (second table); without it, another check catches them, so the checks back each other up. In the repair row, 'correct removed' are sentences the repair fixes (a spelling slip, a wrong or extra citation) that would otherwise be hidden. Labels are of the sentences as written, so a repaired sentence keeps the label of its original wording.

Wrong sentences each check is the first to catch, with every check on:

| check | planted, development | planted, fresh | Qwen2.5-7B, fresh (labelled) | Phi-3.5-mini, fresh (labelled) |
|---|---|---|---|---|
| Citation exists (V1) | 0 | 0 | 0 | 8 |
| Own paper excluded (V7) | 0 | 0 | 0 | 0 |
| Section matches (V5) | 9 | 1 | 0 | 7 |
| Present / absent as recorded (V2) | 60 | 60 | 0 | 0 |
| Not recorded is not absent (V2) | 60 | 60 | 0 | 13 |
| Cited finding named (V3) | 0 | 0 | 7 | 6 |
| Broader term kept (V3) | 170 | 183 | 11 | 4 |
| No finding nothing cited is about (V3) | 49 | 47 | 0 | 0 |
| Numbers match (V4) | 92 | 76 | 0 | 6 |
| No overclaim or guess (V6) | 60 | 60 | 0 | 3 |
| Disease link cites knowledge (V6) | 0 | 0 | 0 | 4 |
| No other disease (V6) | 12 | 14 | 0 | 0 |
| No risk wording (V6) | 85 | 83 | 0 | 0 |
| No uncited tumour (V6) | 0 | 0 | 0 | 0 |
| Gene belongs to disease (V8) | 12 | 17 | 0 | 0 |
