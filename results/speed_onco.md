# Speed (onco)

Machine: Intel(R) Xeon(R) Processor @ 2.10GHz, 2 cores, Python 3.13.18 (`python scripts/speed_onco.py`). One process, no GPU.

- Start-up (knowledge base, ontology, published patients, rankers): **7.1 s**, once per server.
- One patient, end to end (ranking, referral rules, next tests, checked explanations of the top 8 diseases): median **8.25 s** on first run, 8.93 s when run again (range 6.25-18.08 s, 5 published examples).
- Part 4 checks: median **0.2 ms** per sentence, 95th percentile 85.0 ms (782 sentences of the planted fresh set).

| example | findings | first run (s) | again (s) |
|---|---|---|---|
| carney complex | 14 | 18.08 | 11.57 |
| men1 | 17 | 11.19 | 11.87 |
| men2a | 4 | 8.25 | 8.93 |
| peutz jeghers | 3 | 7.13 | 6.74 |
| rhabdoid predisposition | 3 | 6.25 | 6.06 |
