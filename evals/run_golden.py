"""Run the golden set against the real pipeline and save the evidence.

    python -m evals.run_golden                         live: real embeddings, real model (needs the key)
    COURSEMATE_OFFLINE=1 python -m evals.run_golden    offline stand-ins: measures retrieval only
    python -m evals.run_golden --k 5                   same set, another setting: compare the runs
    python -m evals.run_golden --no-judge              code checks only (no judge calls)

Build the index for the same mode first (python -m src.index). Writes
evals/results/<timestamp>-<mode>-k<k>.json and exits 1 if the pass rate is below threshold.
Offline, only "right sources retrieved" means much: the stand-in model cannot judge meaning,
so offline runs skip the judge.

Lab 9 additions (from Lab-9/templates/run_golden_starter.py, the three parts marked NEW):
`must_match` in score(), passes() (code checks first, then the judge, only for answers that
passed them), and the exit code on the last line, which CI uses as the gate. Every judged item
keeps the judge's score and reason in the results file, pass or fail: Audit A2 needs both.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

from evals.judge import JUDGE_MODEL, THRESHOLD, judge
from src.providers import where
from src.answer import DEFAULT_K, answer
from src.index import load
from src.llm import CHAT_MODEL, OFFLINE, embed_model_name

GOLDEN = Path("evals/golden.yaml")
RESULTS = Path("evals/results")
CORPUS = Path("data/corpus")


def score(item: dict, result) -> tuple[bool, list[str]]:
    """Pass or fail one golden question, with every reason it failed."""
    why = []
    if result.status != item["expect"]:
        why.append(f"expected {item['expect']}, got {result.status} ({result.reason or 'no reason'})")
    if item["expect"] == "answered":
        cited = {s["doc_id"] for s in result.sources}
        why += [f"did not cite {d}" for d in item.get("must_cite", []) if d not in cited]
        text = result.text.lower()
        why += [f"did not mention '{m}'" for m in item.get("must_mention", []) if m.lower() not in text]
        pattern = item.get("must_match")                                    # NEW in Lab 9
        if pattern and not re.search(pattern, result.text):
            why.append(f"did not match the pattern {pattern}")
    return (not why), why


def sources_text(result, corpus: Path = CORPUS) -> str:
    """The documents the answer cited, whole, as the judge reads them."""
    docs = dict.fromkeys(s["doc_id"] for s in result.sources)
    return "\n\n".join((corpus / f"{d}.md").read_text(encoding="utf-8") for d in docs)


def passes(item: dict, result, judge=judge, seen: dict | None = None) -> tuple[bool, list[str]]:   # NEW in Lab 9
    """Code first; the judge only reads what code let through, and never a refusal.
    `seen`, if given, receives the judge's score and reason, so the results file keeps them."""
    ok, why = score(item, result)
    if ok and judge and item["expect"] == "answered":
        points, reason = judge(item["question"], sources_text(result), result.text)
        if seen is not None:
            seen.update(judge_score=round(points, 2), judge_reason=reason)
        if points < THRESHOLD:
            ok, why = False, [f"judge {points:.2f}: {reason}"]
    return ok, why


def run(k: int = DEFAULT_K, judge=judge) -> dict:
    spec = yaml.safe_load(GOLDEN.read_text(encoding="utf-8"))
    index = load()
    rows = []
    for item in spec["items"]:
        result = answer(index, item["question"], k=k)
        seen: dict = {}
        ok, why = passes(item, result, judge=judge, seen=seen)
        found = set(item.get("must_cite", [])) <= set(result.retrieved)   # retrieval only
        rows.append({"id": item["id"], "type": item["type"], "pass": ok, "why": why,
                     "retrieved_must_cite": found, "retrieved": result.retrieved,
                     "status": result.status, "answer": result.text,
                     "cited": [s["doc_id"] for s in result.sources], **seen})
        print(f"{'PASS' if ok else 'FAIL'}  {item['id']}  {item['type']:<9}  "
              f"{'' if found else '[source not retrieved] '}{item['question']}")
        for w in why:
            print(f"        {w}")
    passed = sum(r["pass"] for r in rows)
    found = sum(r["retrieved_must_cite"] for r in rows)
    report = {"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "mode": "offline" if OFFLINE else "live",
              "chat_model": "offline/extractive" if OFFLINE else CHAT_MODEL,
              "embed_model": embed_model_name(), "k": k,
              "judge_model": where(JUDGE_MODEL)[2] if judge else None,     # Lab 11: the path's model, from the table
              "passed": passed, "total": len(rows), "pass_rate": round(passed / len(rows), 2),
              "threshold": spec["threshold"], "retrieval_rate": round(found / len(rows), 2), "items": rows}
    RESULTS.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y-%m-%d-%H%M")
    (RESULTS / f"{stamp}-{report['mode']}-k{k}.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"\n{passed}/{len(rows)} passed · pass rate {report['pass_rate']:.2f} · threshold {spec['threshold']}"
          f" · right sources retrieved {found}/{len(rows)}")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=DEFAULT_K)
    ap.add_argument("--no-judge", action="store_true")
    args = ap.parse_args()
    if OFFLINE and not args.no_judge:
        print("offline: the stand-in model cannot judge, so this run uses code checks only\n")
    r = run(k=args.k, judge=None if args.no_judge or OFFLINE else judge)
    sys.exit(0 if r["pass_rate"] >= r["threshold"] else 1)        # the gate: CI fails below the threshold
