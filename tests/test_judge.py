"""Lab 9 tests, from Lab-9/templates/test_judge.py. Five tests, all offline: the "judge" is a small
function written here, so each test decides the score. No key, no cost.

ADAPT: the results are CourseMate Answer objects (src/answer.py), the shape run_golden.py scores,
and the item is golden question g1.
"""
from evals.run_golden import passes, score
from src.answer import REFUSAL, Answer

ITEM = {"question": "What is the late penalty for HW1?", "expect": "answered",
        "must_cite": ["homework/lab-1"], "must_mention": ["10%"]}
GOOD = Answer("answered", "The late policy for HW1 is a penalty of minus 10% per 24 hours, up to 72 hours [1].",
              [{"n": 1, "doc_id": "homework/lab-1"}])
REFUSED = Answer("refused", REFUSAL)


def a_judge(points, reason="because"):
    """A fake judge that always gives the same score, and remembers what it was asked."""
    calls = []

    def judge(question, sources, answer):
        calls.append(answer)
        return points, reason
    judge.calls = calls
    return judge


def test_a_good_answer_passes_both_checks():
    assert passes(ITEM, GOOD, judge=a_judge(0.9)) == (True, [])


def test_a_low_judge_score_fails_with_the_reason_in_words():
    ok, why = passes(ITEM, GOOD, judge=a_judge(0.4, "a claim is not in the sources"))
    assert not ok and why == ["judge 0.40: a claim is not in the sources"]


def test_the_judge_is_not_paid_when_a_code_check_already_failed():
    judge = a_judge(1.0)
    wrong = Answer("answered", GOOD.text, [])                     # right words, no source
    ok, why = passes(ITEM, wrong, judge=judge)
    assert not ok and judge.calls == []


def test_a_refusal_is_checked_by_code_only():
    judge = a_judge(0.0)
    assert passes({"question": "Which room is the midterm exam in?", "expect": "refused"}, REFUSED,
                  judge=judge) == (True, [])
    assert judge.calls == []


def test_must_match_fails_an_answer_in_the_wrong_shape():
    item = {"expect": "answered", "must_match": r"\d{1,2} [A-Z][a-z]+ \d{4}.{0,15}23:59"}   # golden g10
    dated = Answer("answered", "It is due Tuesday 20 October 2026, 23:59 (Tbilisi time) [1].", GOOD.sources)
    vague = Answer("answered", "It is due before Week 5 [1].", GOOD.sources)
    assert score(item, dated)[0]
    assert not score(item, vague)[0]
