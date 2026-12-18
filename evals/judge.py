"""The judge (Lab 9). From Lab-9/templates/judge_starter.py, with its three ADAPT lines filled.

A judge is a second model that reads an answer against its sources and gives a score from 0 to 1.
It is asked one narrow question, and it never sees an answer that already failed a code check
(evals/run_golden.py, passes()).

It calls complete_tools() directly, not complete() in src/router.py: a judge must be one named
model from another family, and the router's chain would hand the question to whichever model
answers first.
"""
from __future__ import annotations

import json
import re

from src.llm import complete_tools as one_call      # ADAPT 0: our one model call; since Lab 8 it takes
                                                    # (messages, tools, timeout=..., model=...)

JUDGE_MODEL = "judge"                                # ADAPT 1: a path in src/providers.py, never the answering family
THRESHOLD = 0.70                                    # the course standard; raise it later, never lower it

# ADAPT 2: the first line says what CourseMate is. The scoring question is the starter's, unchanged.
RUBRIC = """You are grading an answer from KIU CourseMate, an assistant that answers students' questions about the CS6920 course using only the course documents.
Question: {question}
Sources the assistant was given:
{sources}
Answer: {answer}
Is every claim in the answer supported by the sources? Score from 0 to 1.
Reply with JSON only, like {{"score": 0.0, "reason": "one sentence"}}"""


def judge(question: str, sources: str, answer: str) -> tuple[float, str]:
    prompt = RUBRIC.format(question=question, sources=sources, answer=answer)
    reply = one_call([{"role": "user", "content": prompt}], [], timeout=30, model=JUDGE_MODEL)
    found = re.search(r"\{.*\}", reply.get("content") or "", re.S)       # the JSON object in the reply
    try:
        data = json.loads(found.group(0))
        return float(data["score"]), str(data["reason"])
    except (AttributeError, KeyError, TypeError, ValueError):
        return 0.0, "the judge's reply could not be read"             # no evidence is not a pass
