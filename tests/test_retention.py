"""The two logs keep a line for 30 days (src/retention.py), and the app deletes older lines when it starts."""
import json
from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from src import retention
from src.app import app

NOW = datetime(2026, 12, 11, 12, 0, tzinfo=timezone.utc)


def line(days_ago: float, **extra) -> str:
    return json.dumps({"ts": (NOW - timedelta(days=days_ago)).isoformat(timespec="seconds"), **extra})


def test_a_line_older_than_30_days_is_deleted_and_a_younger_one_kept(tmp_path):
    log = tmp_path / "answers.jsonl"
    log.write_text("\n".join([line(31, question="old"), line(29, question="new"), "not json"]) + "\n")
    assert retention.prune(log, now=NOW) == 2
    assert [json.loads(l)["question"] for l in log.read_text().splitlines()] == ["new"]
    assert retention.prune(log, now=NOW) == 0                       # nothing left to delete


def test_the_app_prunes_both_logs_when_it_starts(tmp_path, monkeypatch):
    answers, tools = tmp_path / "answers.jsonl", tmp_path / "tools.jsonl"
    monkeypatch.setenv("COURSEMATE_ANSWER_LOG", str(answers))
    monkeypatch.setenv("COURSEMATE_TOOL_LOG", str(tools))
    monkeypatch.setenv("COURSEMATE_NOW", NOW.isoformat())
    answers.write_text(line(40, question="old") + "\n" + line(1, question="new") + "\n")
    tools.write_text(line(45, tool="save_reminder") + "\n")
    with TestClient(app):                                             # startup runs the lifespan
        pass
    assert [json.loads(l)["question"] for l in answers.read_text().splitlines()] == ["new"]
    assert tools.read_text() == ""
