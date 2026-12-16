# KIU CourseMate

Answers KIU students' questions about a course (deadlines, grading, policies) from the official course documents, and says so when the answer isn't there. CS6920 capstone · Fall 2026 · team Make Sense? · Nikoloz Tsikaridze, Guram Tsiklauri

**Status:** Week 4 · `POST /ask/grounded` answers questions about CS6920 from 12 course documents, cites the section every sentence came from, and refuses when it cannot. Every model call logs tokens, cost and latency.

## The problem
Course information at KIU is spread across syllabi, GitHub READMEs, Teams posts and emails. Students miss deadlines or ask the same question the instructor answered last week, and instructors answer it again.

## Demo
[2-minute narrated video, YouTube Unlisted: link] · [backup demo video, Week 14] · [deployed URL, from Week 12]

## Run it
```
export OPENROUTER_API_KEY=...          # your own key, never in a file
pip install -r requirements.txt && uvicorn src.app:app --reload
pytest
```
Grounded answers (Week 4):
```
python -m src.index                                   # chunk + embed data/corpus/ into data/index/
python -m evals.run_golden                            # golden set, live; writes evals/results/
python -m evals.usage_summary                         # cost and latency from logs/
uvicorn src.app:app --reload
curl -s localhost:8000/ask/grounded -H 'content-type: application/json' \
  -d '{"question": "When is HW1 due?"}'
```
Deadline from a photo (Week 3):
```
curl -s -F image=@tests/images/clean.jpg localhost:8000/deadline/photo
python -m evals.run_images                            # the four test photos, live; writes evals/results/
```
Without a key: `export COURSEMATE_OFFLINE=1` uses stand-in models (tests and CI do this).

## How it works
1. `src/courses.py` loads `data/courses/<course-id>.md` and splits it into sections at `## ` headings.
2. `src/retrieve.py` scores sections by keyword overlap with the question and keeps the top 3 (max 4,000 characters). No match → fixed refusal, no model call.
3. `src/llm.py` sends only those sections to the model on the current path (`COURSEMATE_PATH`, default `cheap`; every path is in `src/providers.py`), `max_tokens` 300, and logs usage to `logs/usage.jsonl`.
4. `src/app.py` (FastAPI) returns `answer`, `found` and `sources`.

Key decisions: [docs/decisions/](docs/decisions/)

## Where each pattern lives

The page from the Week 12 lecture (slide 4) for our repo: pick any two rows and follow them to the file and the test.

| # | Pattern | Where it lives in our repo | A reader can check |
|---|---|---|---|
| 1 | Context as Budget | `src/llm.py`: `log_usage()` writes one line per model call with path, model, tokens, cost and latency to `logs/usage.jsonl`; `evals/usage_summary.py` totals it | `tests/test_ask.py::test_ac4_each_model_call_writes_one_usage_line`, `tests/test_llm_week4.py::test_text_only_call_sends_no_image_and_logs_cost` |
| 2 | Spec Before Code | `docs/spec.md`, `AGENTS.md` | the `test_ac*` tests in `tests/test_ask.py`, one per acceptance criterion |
| 3 | Uncertainty-Aware UX | `src/deadline_extract.py`, `src/deadline_checks.py`: every field has value, evidence and confidence; `decide()` routes a weak field to "confirm" | `tests/test_deadline_checks.py::test_a_guessed_date_without_evidence_is_hard_even_at_high_confidence` |
| 4 | Grounded Generation | `src/answer.py`: retrieve, answer only from the sources, cite `[n]` or refuse | `tests/test_answer.py::test_every_sentence_needs_a_citation`, `::test_citation_to_a_source_never_retrieved_is_rejected` |
| 5 | Tool Contract | `src/contracts.py` (`extra="forbid"`, patterns, bounds), `call_tool()` in `src/act.py` | `tests/test_act.py::test_invalid_arguments_never_reach_the_tool` |
| 6 | Session State | `src/memory.py`, `docs/state-contract.md`; "Forget me" is `DELETE /me/memory` | `tests/test_state.py::test_me_memory_shows_and_forgets` |
| 7 | Supervised Autonomy Loop | `src/agent.py`: `LOOP_TOOLS`, `MAX_STEPS`, `NEEDS_YES`, `confirm()`; `POST /plan`, `POST /plan/confirm` | `tests/test_agent.py::test_the_gate_blocks_until_a_person_says_yes` |
| 8 | Fallback Chain | `src/router.py`, `CHAINS` (starts on `COURSEMATE_PATH`), `docs/fallback-plan.md` | `tests/test_router.py` |
| 9 | Golden Set Gate | `evals/golden.yaml`, `evals/judge.py`, the "golden set gate" step in CI | the red run that blocked a merge: [https://github.com/NTsik0/TeamRepoAIPoweredApps/actions/runs/49020034389](https://github.com/NTsik0/TeamRepoAIPoweredApps/actions/runs/49020034389) (pull request #40) |
| 10 | Least-Privilege Deployment | `src/guard.py`: `allow()`, `fence()`, `RULE`, `check_secrets()` | `tests/test_guard.py`, `tests/test_finding.py`, `docs/red-team.md` |
| 11 | Portable Core | `src/providers.py` (every model name and supplier), `src/llm.py` (the only file that talks to one) | `tests/test_seam.py`, `docs/paths.md` |

**Not yet:** 0 rows. Every pattern has a file and a check above.

## Does it work? (evidence)
| What we measure | Result | Where |
|---|---|---|
| Unit tests | passing in CI | Actions tab, workflow `ci` |
| Golden set | [x / 5 in Week 4 · x / 10 at threshold 0.70 from Week 11] | `evals/` |
| Cost per request | [$, from Week 4] | `logs/usage.jsonl` |
| p95 latency | [s, from Week 4] | `logs/usage.jsonl` |

## Case study
[docs/case-study.md: what we built, what we delegated, what we measured, what we would change · from Week 13]

## Team and how we work
Nikoloz Tsikaridze (repo keeper), Guram Tsiklauri (spec keeper) · Team rules: [docs/TEAM-REPO.md](docs/TEAM-REPO.md) · Spec: [docs/spec.md](docs/spec.md) · Delegation log: [docs/delegation-log.md](docs/delegation-log.md) · Journals: [docs/journal/](docs/journal/) · Team contract: [TEAM-CONTRACT.md](TEAM-CONTRACT.md)
