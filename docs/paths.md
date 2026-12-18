# Paths · 2026-12-19

`python -m evals.benchmark cheap direct open-hosted`

| PATH | MODEL | USD PER 1,000 QUESTIONS | GOLDEN SET | MEDIAN WAIT |
|---|---|---|---|---|
| cheap | google/gemini-3.8-flash | $1.32 | 8/10 | 3.5 s |
| direct | gemini-3.8-flash | $1.32 | did not run | httpx.HTTPStatusError: Server error '503 Service Unavailable' |
| open-hosted | openai/gpt-oss-20b | $0.03 | 4/10 | 2.4 s |

Prices from the price pages, checked 2026-12-08, for 1429 tokens in and 66 out per question (the median of 44 real grounded answers in logs/usage.jsonl). Golden set (judge included) and wait measured on 2026-12-19.

`direct`: a 7 s pause before each question (the supplier's free-tier rate limit), not counted in the wait.
