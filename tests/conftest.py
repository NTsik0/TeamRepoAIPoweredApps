"""Every test runs offline: no key, no network, no cost. Logs and state go to a temp folder.
For the tools (Week 5) and the memory store (Week 6), today is pinned to Wednesday 28 October 2026.
Both clocks: if only one is pinned, reminders saved for "today" expire on the real date and the tests age out."""
import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="coursemate-tests-")
os.environ["COURSEMATE_OFFLINE"] = "1"
os.environ["COURSEMATE_LOG_PATH"] = os.path.join(_tmp, "usage.jsonl")
os.environ["COURSEMATE_ANSWER_LOG"] = os.path.join(_tmp, "answers.jsonl")
os.environ["COURSEMATE_TOOL_LOG"] = os.path.join(_tmp, "tools.jsonl")
os.environ["COURSEMATE_ROUTER_LOG"] = os.path.join(_tmp, "router.jsonl")   # Week 8: the router never writes to logs/
os.environ["COURSEMATE_TODAY"] = "2026-10-28"
os.environ.pop("COURSEMATE_MIN_SCORE", None)
os.environ.pop("COURSEMATE_STUDENT", None)
os.environ["COURSEMATE_NOW"] = "2026-10-28T08:00:00+00:00"   # the store's clock, same day as COURSEMATE_TODAY
os.environ.pop("OPENROUTER_API_KEY", None)

from pathlib import Path  # noqa: E402

import pytest  # noqa: E402

from src.chunk import load_corpus  # noqa: E402
from src.index import build  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def index():
    return build(load_corpus(ROOT / "data" / "corpus"))


@pytest.fixture(autouse=True)
def fresh_state(tmp_path, monkeypatch):
    """Every test starts with no saved reminders."""
    monkeypatch.setenv("COURSEMATE_STATE_DIR", str(tmp_path / "state"))


@pytest.fixture(autouse=True)
def _a_fresh_minute_for_every_test():
    """Lab 10: the guard counts requests per user per minute in memory. Every test starts at zero."""
    from src import guard
    guard.SEEN.clear()
