# Case study · KIU CourseMate

*Team Make Sense? · Nikoloz Tsikaridze (NTsik0), Guram Tsiklauri (Gaaa-3) · CS6920, Fall 2026 · written 2026-12-26, updated after Demo Day*

## What we built

A course assistant that answers KIU students' questions about CS6920 (deadlines, grading, rules) from the course's own 12 pages, cites the page every sentence came from, and refuses when the pages do not answer. The problem is our own: in October the HW1 deadline moved by a week, the new date was on the HW1 page, the old one was still on the Lab 1 page, and the late-penalty rule was only on the old page.

It grew one pattern a week, each with a file and a test (README, "Where each pattern lives"):

| Weeks | What was added | Where |
|---|---|---|
| 1 to 2 | a spec before code, one usage line per model call | `docs/spec.md`, `src/llm.py` |
| 3 | deadlines read from a photo, with evidence and confidence per field | `src/deadline_extract.py`, `src/deadline_checks.py` |
| 4 | grounded answers: hybrid search, citations or a refusal | `src/search.py`, `src/answer.py` |
| 5 | typed tool contracts, the same tools as an MCP server | `src/contracts.py`, `src/act.py`, `src/mcp_server.py` |
| 6 | a streamed chat with memory, and "forget me" | `src/chat.py`, `src/memory.py` |
| 7 | a supervised loop: 6 steps at most, a yes before anything is saved | `src/agent.py` |
| 8 | a fallback chain to a model from another company | `src/router.py` |
| 9 | the golden set gate: 10 questions, code checks, a judge, in CI | `evals/` |
| 10 | the guard: a rate limit, secrets checked at startup, untrusted text fenced | `src/guard.py` |
| 11 | a portable core: every model in one table, switched by one setting | `src/providers.py` |

## What we delegated

Almost all of the code was written by a coding agent (Claude, Opus 5.5), at rung 3: the agent edits, a person reads every line. The 12 entries in [`delegation-log.md`](delegation-log.md) record each task, what came back wrong and how we caught it. Three rules held all semester: the agent plans first and asks about anything that is a team decision; the agent never merges (every pull request was approved and merged by a person, protected by the `protect-main` rule); the team writes the golden questions' intent, the thresholds and the decisions (`docs/decisions/`).

What the agent got wrong most often was not syntax but fit: starter code that assumed another library (Lab 8's error check did not know `httpx`, so a real outage would never have reached the backup model), and tests that measured the wrong thing (the offline judge failed every answer until offline runs skipped it). We caught these by running the suite in a clean Python 3.11 like CI's, and by mutation: break a line on purpose, and a named test must fail.

What we did not delegate: the live runs with a key (the agent never saw one), the red-team session, the hand scoring of the judge, and the journals.

## What we measured

| | Goal | Result |
|---|---|---|
| Golden set, live, judge included | 0.70 | 7/10 at the first gate run, 8/10 on 2026-12-19 and 2026-12-26 |
| Backup model (plan B) | | 6/10: below the gate, kept only as a stand-in |
| Cost per question | under $0.003 | $0.0013 |
| Latency | p95 under 3 s | p95 14.1 s in Week 4, 9.2 s on 2026-12-26: not met |
| Red team | | 7 attempts, 1 finding fixed with a test |
| Cheapest path (`open-hosted`) | | 44 times cheaper, 4/10: rejected |

Sources: [`paths.md`](paths.md), [`gate-proof.md`](gate-proof.md), [`audit.md`](audit.md).

The number that changed our minds most: the gate's first failures were all refusals of questions our sources do answer. CourseMate's weakness was refusing too much, not inventing. A prompt fix made it worse and was reverted; the real cause was our own citation check (decision 0006).

## What we would change

- **Sign-in before memory.** The user is still an `X-Student-Id` header, so the rate limit and "someone else's data" only hold for honest callers. We would build identity before the first feature that remembers anything.
- **Run the live golden set before the lab, not after**, and against every model in the chain: the backup answered real questions in production before it had ever run the ten.
- **Latency as a gate, not a number in the README.** We measured p95 at 14.1 s in Week 4 (9.2 s now) and never made it fail a build.
- **Do each lab in its own week.** Several of ours were built days later, when we could no longer ask in the room.
