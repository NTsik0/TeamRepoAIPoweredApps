"""How long the two logs keep a line (docs/state-contract.md, Milestone 2 audit B3).

logs/answers.jsonl holds every grounded question's text (no student id) and logs/tools.jsonl every tool
call with its arguments and the student's hash. Neither is memory the student can see, so the product
deletes their lines itself: a line older than LOG_LIFETIME is removed when the app starts, the same moment
memory.expire() deletes expired rows. A question can contain a name; it does not stay for good.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta
from pathlib import Path

from src import memory

LOG_LIFETIME = timedelta(days=30)


def log_paths() -> list[Path]:
    return [Path(os.environ.get("COURSEMATE_ANSWER_LOG", "logs/answers.jsonl")),
            Path(os.environ.get("COURSEMATE_TOOL_LOG", "logs/tools.jsonl"))]


def _young(line: str, cutoff: datetime) -> bool:
    try:
        return datetime.fromisoformat(json.loads(line)["ts"]) >= cutoff
    except (ValueError, KeyError, TypeError):
        return False                       # a line we cannot date is not kept for good either


def prune(path: Path, now: datetime | None = None) -> int:
    """Delete the lines older than LOG_LIFETIME from one log. Returns how many were deleted."""
    if not path.exists():
        return 0
    cutoff = (now or memory.now()) - LOG_LIFETIME
    lines = path.read_text(encoding="utf-8").splitlines()
    kept = [l for l in lines if l.strip() and _young(l, cutoff)]
    if len(kept) != len(lines):
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text("".join(l + "\n" for l in kept), encoding="utf-8")
        tmp.replace(path)                  # written whole, then swapped: a crash never leaves half a log
    return len(lines) - len(kept)


def prune_logs() -> int:
    return sum(prune(p) for p in log_paths())
