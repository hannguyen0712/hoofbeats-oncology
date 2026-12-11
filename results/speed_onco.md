# Speed (onco)

Machine: Intel(R) Xeon(R) Processor @ 2.10GHz, 2 cores, Python 3.13.18 (`python scripts/speed_onco.py`). One process, no GPU.

- Start-up (knowledge base, ontology, published patients, rankers): **6.8 s**, once per server.
- One patient, end to end (ranking, referral rules, next tests, checked explanations of the top 8 diseases): median **0.13 s** on first run, 0.11 s when run again (range 0.11-5.46 s, 5 published examples).
- Part 4 checks: median **0.2 ms** per sentence, 95th percentile 1.6 ms (782 sentences of the planted fresh set).

| example | findings | first run (s) | again (s) |
|---|---|---|---|
| carney complex | 14 | 5.46 | 0.20 |
| men1 | 17 | 0.24 | 0.20 |
| men2a | 4 | 0.13 | 0.11 |
| peutz jeghers | 3 | 0.11 | 0.09 |
| rhabdoid predisposition | 3 | 0.11 | 0.09 |
