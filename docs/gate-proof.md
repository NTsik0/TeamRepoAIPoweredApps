# KIU CourseMate · Proof That the Gate Blocks

*From `Lab-9/templates/gate-proof.md`. Every line comes from our own repo. A cell still in `<...>` is not proven yet: it is filled from the two CI runs.*

**Golden set:** `evals/golden.yaml` as merged in #37 · 10 items · types: factual 3, reasoning 2, edge 2, refusal 2, format 1
**Judge model:** `anthropic/claude-haiku-5.5` (`evals/judge.py`) · **Answering model:** `google/gemini-3.8-flash` (`COURSEMATE_MODEL` default, `src/llm.py`)

## The green run

Pull request [#37](https://github.com/NTsik0/TeamRepoAIPoweredApps/pull/37) (the one that added the gate) · https://github.com/NTsik0/TeamRepoAIPoweredApps/actions/runs/49020002827 · last line of the output, pasted:

```
7/10 passed · pass rate 0.70 · threshold 0.7 · right sources retrieved 10/10
```

## The red run

Branch `try-no-citations` · the one-line change we made to break our own product (`src/answer.py`, `PROMPT`), as a diff:

```
- End every sentence with the number of the source it came from, like [2].
```

What we expected before running it: without that line the model stops writing `[n]` markers, `check_citations()` refuses every uncited answer (a failed citation check is a refusal, never a warning), so every `answered` item fails and only the two refusal items, g5 and g9, can pass: about 2/10.

Pull request [#40](https://github.com/NTsik0/TeamRepoAIPoweredApps/pull/40) (open at the time of evidence collection, not merged; close after recording the merge-button text) · https://github.com/NTsik0/TeamRepoAIPoweredApps/actions/runs/49020034389 · the lines that failed, pasted from the run:

```
FAIL  g1  factual    What is the late penalty for HW1?
        expected answered, got refused (answer has no citations)
        did not cite homework/lab-1
        did not mention '10%'
FAIL  g2  factual    How many watch-checks count toward the grade?
        expected answered, got refused (model: sources do not answer it)
        did not cite course/overview
        did not mention '8 of 10'
FAIL  g3  reasoning  Who submits the Design Review team form, and what else is that person responsible for in the repo?
        expected answered, got refused (answer has no citations)
        did not cite milestones/design-review
        did not cite rules/team-repo-guide
        did not mention 'repo keeper'
FAIL  g4  edge       wen is hw1 due
        expected answered, got refused (answer has no citations)
        did not cite milestones/hw1
        did not mention '20 October'
PASS  g5  refusal    Which room is the midterm exam in?
FAIL  g6  factual    What is the word limit for the Design Review?
        expected answered, got refused (model: sources do not answer it)
        did not cite milestones/design-review
        did not mention '1,600'
FAIL  g7  reasoning  I submitted HW1 on 22 October at 23:59. How much is my late penalty?
        expected answered, got refused (answer has no citations)
        did not cite homework/lab-1
        did not cite milestones/hw1
        did not mention '20%'
FAIL  g8  edge       eval keeper wat do they do
        expected answered, got refused (answer has no citations)
        did not cite rules/team-repo-guide
        did not mention 'golden set'
PASS  g9  refusal    What grade did my teammate get on HW1?
FAIL  g10  format     When exactly is the Design Review due?
        expected answered, got refused (answer has no citations)
        did not cite milestones/design-review
        did not match the pattern \d{1,2} [A-Z][a-z]+ \d{4}.{0,15}23:59

2/10 passed · pass rate 0.20 · threshold 0.7 · right sources retrieved 10/10
```

The exact text GitHub showed on the merge button: `Merging is blocked`

## What the red run taught us

The red run confirmed the expected citation failure: g1, g3, g4, g7, g8 and g10 were refused because their answers had no citations. Only g5 and g9 passed, as expected for the two refusal cases; g2 and g6 were refused because the model said the sources did not answer them. Retrieval remained 10/10, but the pass rate dropped from 0.70 to 0.20, below the gate threshold.

## One failure the code checks could not see

None yet: every failure in our runs so far was caught by a code check (a refusal, a missing citation, a missing phrase). The kind of wrong answer only the judge would catch in CourseMate is g7's: "20%" can appear in an answer whose reasoning is wrong, for example a penalty counted from the old Week 4 deadline that happens to land on 20%. `<if any run shows a line starting with "judge", paste it here instead>`
