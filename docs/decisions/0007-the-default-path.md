# 0007 · The default path stays `cheap`; `direct` is the door out of OpenRouter

**Date:** 2026-12-19 · **Decided by:** Nikoloz Tsikaridze · **Evidence:** [`docs/paths.md`](../paths.md), measured 2026-12-19

**Context.** Lab 11 put every model name in `src/providers.py` and gave CourseMate paths that one setting (`COURSEMATE_PATH`) switches between. Until now every answer went through one gateway, OpenRouter: our Week 8 backup (Haiku) is another model behind the same door. We measured the golden set on three paths.

| Path | Golden set | Median wait | USD per 1,000 questions |
|---|---|---|---|
| `cheap`: Gemini 3.8 Flash via OpenRouter | **8/10** | 3.5 s | $1.32 |
| `direct`: the same model from Google, no gateway (free tier) | did not run: `429 Too Many Requests` (first run), `503 Service Unavailable` (second run); the one real question before it took 59 s | n/a | $1.32 at paid prices; $0 on the free tier |
| `open-hosted`: gpt-oss-20b, an open model, via OpenRouter | **4/10** | 2.4 s | $0.03 |

**Decision.** The default stays **`cheap`**: it is the only path at or above our threshold of 0.70, and fast enough (3.5 s). **`direct`** stays in the table as the emergency door if OpenRouter itself is down: it answered a real question correctly with `COURSEMATE_PATH=direct`, and nothing else has to change to use it. **`open-hosted`** is not a fallback for answers: 44 times cheaper, but 4/10 would fail our own gate.

**Alternatives.** Make `open-hosted` the default to save money: our questions would fail six times in ten, which costs a student more than $1.29 per thousand questions saves us. Make `direct` the default to drop the gateway: on the free tier it was rate-limited and overloaded in both runs; it needs a paid Google key before it can carry every student.

**Consequences.** If OpenRouter goes down, one setting moves CourseMate to Google, slowly and with free-tier limits. The fallback chain (`src/router.py`) starts on whatever `COURSEMATE_PATH` names. We re-run `python -m evals.benchmark cheap direct open-hosted` when a price, a model or a supplier changes, and commit the new `docs/paths.md` with its date. The next step for `direct` is a paid key and a full run of the ten questions.

**Update, 2026-12-26: plan B measured.** `python -m evals.benchmark cheap backup --no-save`, live, on my machine:

| Path | Golden set | Median wait | USD per 1,000 questions |
|---|---|---|---|
| `cheap`: Gemini 3.8 Flash via OpenRouter | **8/10** | 3.5 s | $1.34 |
| `backup`: Claude Haiku 5.5 via OpenRouter | **6/10** | 2.6 s | $0.18 |

Prices checked 2026-12-08, for 1,438 tokens in and 69 out per question (the median of 71 real grounded answers). The default does not change: `backup` is below our 0.70 gate. It stays plan B on Demo Day, for a supplier that is slow or failing, because a weaker answer from another company beats no answer; the five demo questions are rehearsed on it first (`docs/demo-day.md`). One caution: the judge is also Claude Haiku 5.5, so on `backup` the judge scores its own family; our seam test only keeps the judge apart from the default path.

