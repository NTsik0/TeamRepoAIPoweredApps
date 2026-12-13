# 0005 · The two logs keep a line for 30 days

**Date:** Week 10 (2026-12-11) · **Decided by:** Nikoloz Tsikaridze

**Context.** The Milestone 2 audit (B3) asks what CourseMate stores, for how long and how it is deleted. `docs/state-contract.md` answered that for memory, but `logs/answers.jsonl` (every grounded question's text, no student id) and `logs/tools.jsonl` (every tool call with its arguments and the student's hash) grew for good, and a question can contain a name.

**Decision.** Both logs keep a line for 30 days (`LOG_LIFETIME` in `src/retention.py`). `retention.prune_logs()` deletes older lines when the app starts, next to `memory.expire()`. Tested in `tests/test_retention.py`.

**Alternatives.** Keep the logs for good: simplest, but the audit would have to say we store questions with no limit. Let "Forget me" delete a student's log lines: the question log has no id to match, and adding one would store more, not less. A shorter lifetime (7 days): too short to compare a month of golden runs and logs.

**Consequences.** A log line older than 30 days is gone, including the evidence for an old failure; a failure we want to keep becomes a golden item or a results file in `evals/results/`, which hold no student data. Deletion runs at startup only, so a server that runs for weeks without a restart keeps older lines until it restarts.
