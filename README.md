# KIU CourseMate

Answers KIU students' questions about a course (deadlines, grading, policies) from the official course documents, and says so when the answer isn't there. CS6920 capstone · Fall 2026 · team Make Sense? · Nikoloz Tsikaridze, Guram Tsiklauri

**Status:** Week 12 (2026-12-26) · every pattern of the course has a file and a check (map below) · `main` is green in CI · next: the Week 14 backup video, then Demo Day.

## The problem
Course information at KIU is spread across syllabi, GitHub READMEs, Teams posts and emails. In October our own HW1 deadline moved by a week: the new date was on the HW1 page, the old one was still on the Lab 1 page, and the late-penalty rule was only on the old page. Students miss deadlines or ask the same question the instructor answered last week, and instructors answer it again.

## Demo
**Video:** not yet: the 2-minute narrated video (YouTube Unlisted) is recorded in the Week 14 lab and linked here. **Deployed URL:** none: CourseMate runs on our laptop for the demo (`uvicorn`, below); the user is still a header, not a sign-in, so we do not put it on the public internet (`docs/audit.md`, B1, attempts 6 and 7). **Demo Day plan, roles and plan B:** [docs/demo-day.md](docs/demo-day.md).

## Run it
Python 3.11. From a fresh clone, one command installs, builds the index and starts the app:
```
export OPENROUTER_API_KEY=...          # your own key, never in a file (or: export COURSEMATE_OFFLINE=1, no key)
pip install -r requirements.txt && python -m src.index && uvicorn src.app:app --reload
```
Then open http://127.0.0.1:8000 (the chat page) or http://127.0.0.1:8000/docs (every endpoint, **Try it out**).

| Check | Command |
|---|---|
| Tests (offline, no key, as CI runs them) | `pytest` |
| The golden set, live: 10 questions, code checks, then the judge; exits 1 below 0.70 | `python -m evals.run_golden` |
| Cost and latency from our own log | `python -m evals.usage_summary` |
| Every path, measured (writes `docs/paths.md`) | `python -m evals.benchmark cheap backup` |
| One question | `curl -s localhost:8000/ask/grounded -H 'content-type: application/json' -d '{"question": "When is HW1 due?"}'` |
| A deadline from a photo | `curl -s -F image=@tests/images/clean.jpg localhost:8000/deadline/photo` |

**Which model answers:** one setting, `COURSEMATE_PATH` (default `cheap`). Every path is a row in `src/providers.py`; the plan B for a slow or failing supplier is `COURSEMATE_PATH=backup`, measured at 6/10 against `cheap`'s 8/10, so it is a stand-in, not a default ([decision 0007](docs/decisions/0007-the-default-path.md)). Without a key, `COURSEMATE_OFFLINE=1` uses stand-in models (tests and CI's `pytest` do this).

## How it works
```
question ─► guard (src/guard.py: 20 a minute, untrusted text fenced)
         ─► hybrid search (src/search.py: embeddings + BM25 over 12 course pages, k = 5)
         ─► answer (src/answer.py: JSON {answer, citations, grounded}; every sentence cites [n], or a refusal)
         ─► router (src/router.py: the path in COURSEMATE_PATH, then a model from another company)
         ─► llm (src/llm.py: the only file that talks to a supplier; one usage line per call)
```
1. **Documents.** `src/chunk.py` splits the 12 pages in `data/corpus/` into 111 chunks; `python -m src.index` embeds them into `data/index/` (`src/index.py`).
2. **Grounded answers** (`POST /ask/grounded`). `src/search.py` merges an embedding ranking and a BM25 ranking, `src/answer.py` sends only those chunks, inside the fence, and refuses in four places: nothing relevant retrieved, the model says the sources do not answer, a sentence without a citation, a citation to a source never retrieved.
3. **Chat with memory** (`POST /chat`, the page at `/`). `src/chat.py` streams the answer and `src/memory.py` keeps turns and reminders per student; `GET /me/memory` shows them and `DELETE /me/memory` forgets them. Logs keep a line 30 days (`src/retention.py`).
4. **Tools and the loop** (`POST /act`, `POST /plan`, `POST /plan/confirm`). Every tool has a typed contract (`src/contracts.py`); `src/agent.py` runs at most 6 model turns, and `save_reminder`, the one tool that writes, waits for the student's yes. The same tools are an MCP server (`src/mcp_server.py`).
5. **Deadline photos** (`POST /deadline/photo`). `src/deadline_extract.py` reads value, evidence and confidence per field; `src/deadline_checks.py` accepts, asks to confirm, or rejects.
6. **Models.** `src/providers.py` holds every model name and supplier; `tests/test_seam.py` fails if any other file names one.
7. **The Week 2 first slice** (`POST /ask`, keyword search in `src/retrieve.py`) is kept on purpose: its tests are our spec's acceptance criteria ([decision 0008](docs/decisions/0008-keep-the-week-2-ask.md)). Students get answers from `/ask/grounded` and the chat page.

Key decisions: [docs/decisions/](docs/decisions/) · spec: [docs/spec.md](docs/spec.md)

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
| What we measure | Goal (`docs/spec.md`) | Result | Where |
|---|---|---|---|
| Unit tests | green on every push | 185 passing offline; CI green on `main` | Actions tab, workflow `ci` |
| Golden set, live, judge included | 0.70 or above | **8/10** on `cheap` (2026-12-19 and 2026-12-26); `backup` 6/10 (2026-12-26); the gate runs on every pull request and blocked the red run | [docs/paths.md](docs/paths.md), [docs/gate-proof.md](docs/gate-proof.md) |
| Right sources retrieved | | 10/10, 2026-12-12 | `evals/results/2026-12-13-0002-live-k5.json` |
| Refusals when the documents do not answer | 100% | 2/2 golden refusals (g5, g9) refused, 2026-12-12 | `evals/results/2026-12-13-0002-live-k5.json` |
| Cost per question | under $0.003 | **$0.0013** ($1.34 per 1,000 on 2026-12-26; prices checked 2026-12-08) | [docs/paths.md](docs/paths.md) |
| Latency | p95 under 3 s | golden set median **3.5 s**; every chat call in our log (91, judge runs included): p50 **2.6 s**, p95 **9.2 s** (2026-12-26; 14.1 s in Week 4). Not met; the chat page streams, so the first words come sooner | [docs/paths.md](docs/paths.md), `evals/results/usage-2026-12-26-0143.json` on our machine |
| Red team | | 7 attempts on our own product, 1 finding fixed with a test (pull request #41) | [docs/audit.md](docs/audit.md), B1 and B2 |

**Lab 11 checkpoint:** all five checks are done: `tests/test_seam.py` and `pytest` pass and CI is green on `main`; `cheap` and `direct` each answered a real question; `docs/paths.md` is dated (2026-12-19) and live; decision 0007 names the default and cites the table. Tag `lab11-portable` is on `main`.

**Open, honestly:** the user is an `X-Student-Id` header, not a sign-in, so the rate limit and "someone else's data" hold only for honest callers (`docs/audit.md`, B1, attempts 6 and 7); `direct` has not yet run the ten questions on a paid key, and `backup` passes only 6/10 (decision 0007); p95 latency is above our goal.

## Case study
[docs/case-study.md](docs/case-study.md): what we built, what we delegated, what we measured, what we would change.

## Team and how we work
Nikoloz Tsikaridze (repo keeper), Guram Tsiklauri (spec keeper) · Team rules: [docs/TEAM-REPO.md](docs/TEAM-REPO.md) · Spec: [docs/spec.md](docs/spec.md) · Delegation log: [docs/delegation-log.md](docs/delegation-log.md) · Journals: [docs/journal/](docs/journal/) · Team contract: [TEAM-CONTRACT.md](TEAM-CONTRACT.md)
