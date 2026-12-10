# Phi-3.5-mini, fresh set: second labeller

Files: `phi_labels_main.csv` (main labeller), `phi_labels_second.csv` (all 212 sentences, second labeller).
Both labelled the model's original sentences, blind to the checks' decisions.

    python scripts/score_part4_labels.py results/llm_onco/fresh_microsoft-Phi-3.5-mini-instruct_v3.jsonl \
        results/llm_onco/labels/phi_labels_main.csv results/llm_onco/labels/phi_labels_second.csv

Agreement: 178 of 212 sentences (84%), Cohen's kappa 0.53. The 34 disagreements come mostly from two labelling rules
applied differently, in opposite directions:

| Disagreement | n | Main | Second |
|---|---|---|---|
| "X is absent" / "does not have X" for a finding the record only does not mention | 12 | U (not recorded is not absent) | S |
| a wrong patient item cited next to a knowledge item that supports the sentence ('webbed neck [P2 = Short neck, K2 = Webbed neck]') | 9 | S (K supports the claim) | U (irrelevant P) |
| "the patient may have X" for a finding not recorded | 3 | U (a guess about the patient) | S (notes it as a good hedge) |
| other | 10 | | |

Shown sentences under the current checks, with the second labeller's labels as the reference:

- 158 sentences shown; 143 shown as the model wrote them, 15 shown after a repair.
- Of the 143 unchanged: 1 unsupported by the second labeller's labels (S0058: a knowledge-only sentence; the second labeller asks for the patient item).
- Of the 15 repaired: the second labeller labelled 10 of the originals U, every one for a wrong patient item ("irrelevant P",
  "P does not match K"). The repair points that citation at the patient item for the finding the sentence names
  (`onco/part4.py`, `repair`), which is the error the second labeller marked. These labels are of the original wording, so they do not
  score the repaired sentences; those were not relabelled.

Other notes from the second labeller's review:

- All 9 "supports" sentences Phi wrote for Immunodeficiency 124 and 133 leave out the disease name and frequency
  ("The patient has a decreased total B cell count [P5, K3]"); every other disease's sentences name it (120 of 120).
  Nothing is cut off. The app shows the cited knowledge line, with the disease and frequency, beside each sentence.
- On nearly every "not recorded" sentence the second labeller asks for a patient-side item. The app now shows one: "Nothing recorded
  about X: not in the note or the findings entered".
