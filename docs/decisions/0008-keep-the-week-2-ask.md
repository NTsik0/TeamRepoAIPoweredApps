# 0008 · Keep the Week 2 `POST /ask` as it is; grounded answers stay on `/ask/grounded`

**Date:** 2026-12-26 · **Decided by:** Nikoloz Tsikaridze · **Replaces:** the last step of decision 0003

**Context.** Decision 0003 kept the keyword `POST /ask` until the live golden set passed at 0.70, and then planned to make `/ask` call the grounded pipeline. The gate has passed since Week 11 (8/10, `docs/paths.md`). A reviewer could read `src/retrieve.py`, the keyword scorer behind `/ask`, as a dead file.

**Decision.** Keep `POST /ask` and `src/retrieve.py` unchanged, and say in the README that `/ask` is the Week 2 first slice and `/ask/grounded` is how CourseMate answers. `src/courses.py` is not dead either: the `find_deadlines` tool (`src/tools.py`) reads `data/courses/` through it.

**Alternatives.** Delete `/ask`: this deletes `tests/test_ask.py`, whose `test_ac*` tests are the check for "Spec Before Code" and "Context as Budget" in our pattern map. Switch `/ask` to the grounded pipeline, as 0003 planned: it changes a public response shape (an "ask first" item in AGENTS.md) and rewrites the acceptance-criteria tests two weeks before Demo Day, for no gain to a student, who uses the chat page.

**Consequences.** Two answering endpoints stay. Both pass the guard and log every model call with cost. The demo and the golden set use only the grounded path.
