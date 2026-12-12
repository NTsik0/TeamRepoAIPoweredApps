# KIU CourseMate · Proof That the Gate Blocks

*From `Lab-9/templates/gate-proof.md`. Every line comes from our own repo. A cell still in `<...>` is not proven yet: it is filled from the two CI runs.*

**Golden set:** `evals/golden.yaml` as merged in #37 · 10 items · types: factual 3, reasoning 2, edge 2, refusal 2, format 1
**Judge model:** `anthropic/claude-haiku-5.5` (`evals/judge.py`) · **Answering model:** `google/gemini-3.8-flash` (`COURSEMATE_MODEL` default, `src/llm.py`)

## The green run

Pull request [#37](https://github.com/NTsik0/TeamRepoAIPoweredApps/pull/37) (the one that added the gate) · https://github.com/NTsik0/TeamRepoAIPoweredApps/actions/runs/49020002827 · last line of the output, pasted:

```
<n>/10 passed · pass rate <x.xx> · threshold 0.7 · right sources retrieved <n>/10
```

## The red run

Branch `try-no-citations` · the one-line change we made to break our own product (`src/answer.py`, `PROMPT`), as a diff:

```
- End every sentence with the number of the source it came from, like [2].
```

What we expected before running it: without that line the model stops writing `[n]` markers, `check_citations()` refuses every uncited answer (a failed citation check is a refusal, never a warning), so every `answered` item fails and only the two refusal items, g5 and g9, can pass: about 2/10.

Pull request [#40](https://github.com/NTsik0/TeamRepoAIPoweredApps/pull/40) (closed, not merged) · https://github.com/NTsik0/TeamRepoAIPoweredApps/actions/runs/49020034389 · the lines that failed, pasted from the run:

```
<FAIL lines with their reasons>
<n>/10 passed · pass rate <x.xx> · threshold 0.7 · right sources retrieved <n>/10
```

The exact text GitHub showed on the merge button: `<text>`

## What the red run taught us

`<Two or three sentences, after the run. Which question caught the change, and was it the one we expected? Name the item id. If a question we thought was strong passed anyway, say which and why.>`

## One failure the code checks could not see

None yet: every failure in our runs so far was caught by a code check (a refusal, a missing citation, a missing phrase). The kind of wrong answer only the judge would catch in CourseMate is g7's: "20%" can appear in an answer whose reasoning is wrong, for example a penalty counted from the old Week 4 deadline that happens to land on 20%. `<if any run shows a line starting with "judge", paste it here instead>`
