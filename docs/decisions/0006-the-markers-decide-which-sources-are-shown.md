# 0006 · The [n] markers in the answer decide which sources are shown

**Date:** Week 10 (2026-12-12) · **Decided by:** Nikoloz Tsikaridze

**Context.** `check_citations()` in `src/answer.py` refused an answer when the model's separate `citations` list did not equal the set of `[n]` markers in its text ("citation list and [n] markers disagree"). The live golden runs show this refusing correct, fully cited answers: g3 at k = 8 (2026-10-14) and on 2026-12-12, g7 on 2026-12-06 and 2026-12-12. On 2026-12-12 the gate fell to 6/10 with two of its four failures from this rule alone.

**Decision.** The markers the student sees are what we check and what we show. An answer is refused when it has no markers, when a marker points to a source that was never retrieved, or when a sentence has no marker (all unchanged). The `citations` list no longer causes a refusal, and the sources shown come from the markers (`markers()`), so a list cannot add a source the student never sees. `tests/test_answer.py`: `test_markers_and_list_must_agree` is replaced by `test_the_markers_decide_not_the_models_separate_list` and `test_the_sources_shown_are_the_markers_in_the_text`; both fail on the old code.

**Alternatives.** Keep the rule and change the prompt: a prompt line tried on 2026-12-06 for the other refusals made the run worse and was reverted. Drop `citations` from the `Reply` schema: changes the shape the model fills, and so every golden run, for no extra safety.

**Consequences.** g3 and g7 should stop failing for this reason; the golden set gate (PR #37) shows whether they do. g2 and g6 are still refused by the model itself ("sources do not answer it"); they stay named failures in the audit until a fix for them works.
