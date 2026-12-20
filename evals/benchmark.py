"""Lab 11 · the table: our golden set on each path, side by side, with the date.

From Lab-11/templates/benchmark_starter.py. Adapted for CourseMate: our runner (evals/run_golden.py)
calls answer(), not ask(), so that is what gets timed; the tokens per question are read from our own
logs/usage.jsonl (grounded answers on a real path), not guessed; our offline switch is COURSEMATE_OFFLINE.

    python -m evals.benchmark cheap open             two paths (Step 3)
    python -m evals.benchmark cheap backup open      as many as you like
    python -m evals.benchmark cheap open --no-save   print only, leave docs/paths.md alone

Each path runs in a fresh process with your path variable set (CAMPUSPULSE_PATH=open, or the name
you chose in src/providers.py), exactly as your product would start on it. Nothing from one path
leaks into the next. The table is printed and saved to docs/paths.md: commit that file.

Three numbers per path:
  USD PER 1,000 QUESTIONS  from the price page: PRICES in src/providers.py, times the tokens one
                           question takes (TOKENS_IN, TOKENS_OUT below). Read yours from logs/usage.jsonl
  GOLDEN SET               measured: your ten questions through your product, your judge included
  MEDIAN WAIT              measured: the median seconds one golden question took on that path

This file names no model and no supplier. Keep it that way: tests/test_seam.py reads evals/ too.

The CampusPulse version: Lab-11/examples/campuspulse-portable/evals/benchmark.py
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import date
from pathlib import Path

from src.providers import PATH_VARIABLE, PATHS, PRICES, PRICES_CHECKED, where

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "docs" / "paths.md"
USAGE = ROOT / "logs" / "usage.jsonl"
RUNNER = "evals.run_golden"
OFFLINE = os.environ.get("COURSEMATE_OFFLINE") == "1"


def tokens_per_question() -> tuple[int, int, str]:
    """ADAPT 1: one grounded question in OUR product, the median of the real ones in logs/usage.jsonl."""
    seen = []
    if USAGE.exists():
        for line in USAGE.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if row.get("kind") == "chat" and row.get("path", "cheap") != "offline" and row.get("prompt_tokens"):
                seen.append((row["prompt_tokens"], row.get("completion_tokens", 0)))
    if not seen:
        return 1600, 90, "an estimate (no real grounded answer in logs/usage.jsonl yet)"
    ins, outs = zip(*seen[-200:])
    return int(statistics.median(ins)), int(statistics.median(outs)), f"the median of {len(ins)} real grounded answers in logs/usage.jsonl"


TOKENS_IN, TOKENS_OUT, TOKENS_FROM = tokens_per_question()

# Seconds to wait before each question, per path. Google's free tier allows only a few requests a
# minute and answered our first back-to-back run with 429 (2026-12-19). The pause is not in the wait.
PAUSE_S = {"direct": 7}
HEADER = ["PATH", "MODEL", "USD PER 1,000 QUESTIONS", "GOLDEN SET", "MEDIAN WAIT"]


def one_path(out: str) -> None:
    """Runs inside the child process: your golden set, with a stopwatch around every question."""
    import importlib
    runner = importlib.import_module(RUNNER)
    waits: list[int] = []
    their_answer = runner.answer

    pause = PAUSE_S.get(os.environ.get(PATH_VARIABLE, ""), 0)

    def timed(*args, **kwargs):
        time.sleep(pause)                        # outside the stopwatch
        started = time.perf_counter()
        try:
            return their_answer(*args, **kwargs)
        finally:
            waits.append(int((time.perf_counter() - started) * 1000))
    runner.answer = timed                        # our run() looks answer() up by name: now it is timed
    report = runner.run(judge=None) if OFFLINE else runner.run()   # offline: code checks only, as run_golden does
    Path(out).write_text(json.dumps({"passed": report["passed"], "total": report["total"],
                                     "median_ms": int(statistics.median(waits)) if waits else None}),
                         encoding="utf-8")


def measure(path: str) -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "result.json"
        done = subprocess.run([sys.executable, "-m", "evals.benchmark", "--one", out.as_posix()],
                              cwd=ROOT, env={**os.environ, PATH_VARIABLE: path},
                              capture_output=True, text=True, timeout=1800)
        if out.exists():
            return json.loads(out.read_text(encoding="utf-8"))
        lines = (done.stderr or done.stdout).strip().splitlines() or ["no output"]
        reason = next((l for l in reversed(lines) if "Error" in l or "error" in l), lines[-1])
        return {"error": reason.split(" for url")[0].strip()[:110]}


def price_per_1000(model: str) -> str:
    if model not in PRICES:
        return "not in PRICES"
    price_in, price_out = PRICES[model]
    if (price_in, price_out) == (0.0, 0.0):
        return "no bill"
    return f"${(TOKENS_IN * price_in + TOKENS_OUT * price_out) / 1000:.2f}"


def row(path: str, result: dict) -> list[str]:
    model = where(path)[2]
    if "error" in result:
        return [path, model, price_per_1000(model), "did not run", result["error"]]
    ms = result["median_ms"]
    wait = "not measured" if ms is None else f"{ms} ms" if ms < 1000 else f"{ms / 1000:.1f} s"
    return [path, model, price_per_1000(model), f"{result['passed']}/{result['total']}", wait]


def table(paths: list[str], results: list[dict]) -> str:
    lines = ["| " + " | ".join(r) + " |" for r in [HEADER] + [row(p, r) for p, r in zip(paths, results)]]
    lines.insert(1, "|" + "---|" * len(HEADER))
    today = date.today().isoformat()
    return (f"# Paths · {today}\n\n`python -m evals.benchmark {' '.join(paths)}`\n\n" + "\n".join(lines) +
            f"\n\nPrices from the price pages, checked {PRICES_CHECKED}, for {TOKENS_IN} tokens in and "
            f"{TOKENS_OUT} out per question ({TOKENS_FROM}). Golden set (judge included) and wait "
            f"measured on {today}.\n" +
            "".join(f"\n`{p}`: a {PAUSE_S[p]} s pause before each question (the supplier's free-tier rate "
                    f"limit), not counted in the wait.\n" for p in paths if p in PAUSE_S) +
            ("\nOffline run: every answer was a stand-in, so the golden set and the wait show that the "
             "table works, not how the models compare. Run it live before you commit this file.\n"
             if OFFLINE else ""))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Your golden set on each path, as one dated table.")
    ap.add_argument("paths", nargs="*", help=f"path names from src/providers.py: {', '.join(PATHS)}")
    ap.add_argument("--no-save", action="store_true", help="print the table, do not write docs/paths.md")
    ap.add_argument("--one", help=argparse.SUPPRESS)          # used by measure(), in the child process
    args = ap.parse_args(argv)
    if args.one:
        one_path(args.one)
        return 0
    unknown = [p for p in args.paths if p not in PATHS]
    if not args.paths or unknown:
        print(f"Name paths from src/providers.py: {', '.join(PATHS)}", file=sys.stderr)
        return 2
    results = []
    for path in args.paths:
        print(f"running the golden set on {path} ...", file=sys.stderr)
        results.append(measure(path))
    text = table(args.paths, results)
    print(text)
    if not args.no_save:
        TABLE.parent.mkdir(parents=True, exist_ok=True)
        TABLE.write_text(text, encoding="utf-8")
        print("saved to docs/paths.md: commit it, with the date in it", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
