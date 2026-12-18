"""The only place that talks to a model. Every call is timed and logged with tokens, cost and latency.

Week 2: OpenRouterClient + call_and_log() for the keyword /ask slice.
Week 4: complete_json() (image optional, so the Lab 3 image feature uses it too) and embed(),
        both logged by log_usage(). COURSEMATE_OFFLINE=1 routes both through src/offline.py:
        no key, no network, no cost. Tests and CI use it; real answers need the real model.
Lab 11: the adapter. Model names, supplier addresses and prices live in src/providers.py; every
        function here asks providers.where(path) for a URL, a key and a model. COURSEMATE_PATH picks the
        chat path (default "cheap"), and every log line names the path that answered.
"""
import base64
import json
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

import httpx
import numpy as np

from src import offline, providers

CHAT_PATH = providers.DEFAULT                   # COURSEMATE_PATH=direct moves every chat call
CHAT_MODEL = providers.where(CHAT_PATH)[2]      # for log lines and reports; calls ask by path
EMBED_MODEL = providers.where(providers.EMBED)[2]
USAGE_LOG = Path(os.environ.get("COURSEMATE_LOG_PATH", "logs/usage.jsonl"))
OFFLINE = os.environ.get("COURSEMATE_OFFLINE") == "1"

PRICES = {**providers.PRICES, offline.MODEL: (0.0, 0.0)}     # the dated prices live in src/providers.py


def endpoint(path: str | None, what: str) -> str:
    """The full URL for one path: what is "chat/completions" or "embeddings"."""
    return providers.where(path)[0].rstrip("/") + "/" + what


def extras(path: str | None, streaming: bool = False) -> dict:
    """Compatible is not identical: each supplier's own name for "think a little" and "count my tokens"."""
    if providers.supplier(path) == "openrouter":
        return {"reasoning": {"effort": "low"}, **({"usage": {"include": True}} if streaming else {})}
    return {"reasoning_effort": "low", **({"stream_options": {"include_usage": True}} if streaming else {})}


def cost_usd(model: str, tokens_in: int, tokens_out: int) -> float:
    """Unknown models log a cost of 0.0 rather than crashing the call."""
    price_in, price_out = PRICES.get(model, (0.0, 0.0))
    return round((tokens_in * price_in + tokens_out * price_out) / 1_000_000, 6)


@dataclass(frozen=True)
class LLMResult:
    text: str
    prompt_tokens: int
    completion_tokens: int


class LLMClient(Protocol):
    model: str

    def complete(self, messages: list[dict], max_tokens: int) -> LLMResult: ...


class OpenRouterClient:
    def __init__(self, model: str | None = None, timeout: float = 20.0):
        self.path = model or CHAT_PATH                 # Lab 11: a path name from src/providers.py
        self.model = providers.where(self.path)[2]
        self.timeout = timeout

    def complete(self, messages: list[dict], max_tokens: int) -> LLMResult:
        r = httpx.post(
            endpoint(self.path, "chat/completions"),
            headers={"Authorization": f"Bearer {_key(self.path)}"},
            json={"model": self.model, "messages": messages, "max_tokens": max_tokens},
            timeout=self.timeout,
        )
        r.raise_for_status()
        data = r.json()
        usage = data.get("usage") or {}
        return LLMResult(
            text=data["choices"][0]["message"]["content"].strip(),
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
        )


def call_and_log(client: LLMClient, messages: list[dict], max_tokens: int,
                 course_id: str, log_path: Path) -> LLMResult:
    """Call the model and append one usage line. Never logs the question or the key."""
    start = time.perf_counter()
    result = client.complete(messages, max_tokens)
    latency_ms = round((time.perf_counter() - start) * 1000, 1)
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "course_id": course_id,
        "model": client.model,
        "prompt_tokens": result.prompt_tokens,
        "completion_tokens": result.completion_tokens,
        "cost_usd": cost_usd(client.model, result.prompt_tokens, result.completion_tokens),
        "latency_ms": latency_ms,
    }
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return result


# --- Week 4 ------------------------------------------------------------------

def _key(path: str | None = None) -> str:
    key = providers.where(path)[1]
    if not key:
        raise RuntimeError(f"{providers.key_name(path)} is not set; export it in your shell (names in .env.example)")
    return key


def data_url(image: bytes) -> str:
    return "data:image/jpeg;base64," + base64.b64encode(image).decode("ascii")


def log_usage(model: str, tokens_in: int, tokens_out: int, latency_ms: int, kind: str = "chat",
              path: str | None = None, **extra) -> dict:
    """One line per model call: the log-entry half of the Evidence Rule. Lab 11: it names the path."""
    line = {
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "kind": kind,
        "path": "offline" if OFFLINE else (path or CHAT_PATH),
        "model": model,
        "prompt_tokens": tokens_in,          # includes image tokens when there is an image
        "completion_tokens": tokens_out,
        "cost_usd": cost_usd(model, tokens_in, tokens_out),
        "latency_ms": latency_ms,
        **extra,                             # Week 6: ttft_ms for streams
    }
    USAGE_LOG.parent.mkdir(parents=True, exist_ok=True)
    with USAGE_LOG.open("a", encoding="utf-8") as f:
        f.write(json.dumps(line) + "\n")
    if os.environ.get("COURSEMATE_VERBOSE") == "1":
        print(json.dumps(line), file=sys.stderr)
    return line


def _ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def complete_json(prompt: str, image: bytes | None = None, schema: dict | None = None,
                  max_tokens: int = 1500, path: str | None = None) -> dict:
    """Ask for JSON in a fixed shape. `image` is optional: Lab 3 sends one, Lab 4 does not.
    Lab 11: `path` names who answers (default: COURSEMATE_PATH, else "cheap")."""
    path = path or CHAT_PATH
    if OFFLINE:
        t0 = time.perf_counter()
        out, tokens_in, tokens_out = offline.complete_json(prompt)
        log_usage(offline.MODEL, tokens_in, tokens_out, _ms(t0))
        return out
    content = [{"type": "text", "text": prompt}]
    if image is not None:
        content.append({"type": "image_url", "image_url": {"url": data_url(image)}})
    model = providers.where(path)[2]
    body = {"model": model, "messages": [{"role": "user", "content": content}],
            "temperature": 0, "max_tokens": max_tokens, **extras(path),
            "response_format": {"type": "json_schema",
                                "json_schema": {"name": "reply", "schema": schema or {}, "strict": True}}}
    t0 = time.perf_counter()
    r = httpx.post(endpoint(path, "chat/completions"), headers={"Authorization": f"Bearer {_key(path)}"},
                   json=body, timeout=60)
    r.raise_for_status()
    data = r.json()
    usage = data.get("usage") or {}
    log_usage(data.get("model") or model, int(usage.get("prompt_tokens", 0)),
              int(usage.get("completion_tokens", 0)), _ms(t0), path=path)
    choice = data["choices"][0]
    if choice.get("finish_reason") == "length":
        raise RuntimeError(f"answer cut off at max_tokens={max_tokens}")
    return json.loads(choice["message"]["content"])


def embed(texts: list[str]) -> np.ndarray:
    """Texts in, unit-length vectors out, so a dot product is the cosine similarity."""
    if OFFLINE:
        t0 = time.perf_counter()
        v, tokens = offline.embed(texts)
        log_usage(offline.MODEL, tokens, 0, _ms(t0), kind="embed", path=providers.EMBED)
        return v
    t0 = time.perf_counter()
    r = httpx.post(endpoint(providers.EMBED, "embeddings"),
                   headers={"Authorization": f"Bearer {_key(providers.EMBED)}"},
                   json={"model": EMBED_MODEL, "input": texts}, timeout=60)
    r.raise_for_status()
    data = r.json()
    usage = data.get("usage") or {}
    log_usage(data.get("model") or EMBED_MODEL, int(usage.get("prompt_tokens", 0)), 0, _ms(t0), kind="embed",
              path=providers.EMBED)
    v = np.array([d["embedding"] for d in data["data"]], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def embed_model_name() -> str:
    """The model the index was (or will be) built with. Index and queries must match."""
    return offline.MODEL if OFFLINE else EMBED_MODEL


# --- Week 5 · function calling -----------------------------------------------

def complete_tools(messages: list[dict], tools: list[dict], max_tokens: int = 1500,
                   timeout: float | None = None, model: str | None = None) -> dict:
    """One model turn that may ask for tools. Returns {content, tool_calls, reasoning_details, usage};
    each tool call is {id, name, arguments (a JSON string)}. Logged like every other call.
    The model only ASKS for a tool: src/act.py decides whether it runs.
    Week 8: `model` and `timeout` let src/router.py ask a named model for a limited time. With no
    tools (a plain question through the router), the request carries no `tools` field at all.
    Lab 11: `model` now carries a PATH name from src/providers.py ("cheap", "backup", "judge")."""
    if OFFLINE:
        t0 = time.perf_counter()
        msg, tokens_in, tokens_out = offline.complete_tools(messages, tools)
        log_usage(offline.MODEL, tokens_in, tokens_out, _ms(t0), kind="tools", path=model)
        return msg
    path = model or CHAT_PATH
    model = providers.where(path)[2]
    body = {"model": model, "messages": messages,
            "temperature": 0, "max_tokens": max_tokens, **extras(path)}
    if tools:
        body.update(tools=tools, tool_choice="auto")
    t0 = time.perf_counter()
    r = httpx.post(endpoint(path, "chat/completions"), headers={"Authorization": f"Bearer {_key(path)}"},
                   json=body, timeout=timeout or 60)
    r.raise_for_status()
    data = r.json()
    usage = data.get("usage") or {}
    line = log_usage(data.get("model") or model, int(usage.get("prompt_tokens", 0)),
                     int(usage.get("completion_tokens", 0)), _ms(t0), kind="tools", path=path)
    m = data["choices"][0]["message"]
    calls = [{"id": c["id"], "name": c["function"]["name"], "arguments": c["function"].get("arguments") or "{}"}
             for c in (m.get("tool_calls") or [])]
    return {"content": m.get("content"), "tool_calls": calls, "reasoning_details": m.get("reasoning_details"),
            "usage": {"cost_usd": line["cost_usd"]}}


# --- Week 6 · streaming ---------------------------------------------------------

class Stream:
    """One model turn, streamed. Iterate it for text as it arrives; afterwards read .text,
    .tool_calls, .reasoning_details and .ttft_ms. Tool calls arrive in fragments and are stitched
    by index here; src/chat.py decides whether anything runs (the same gates as Week 5).
    Usage is logged once per stream, after the last chunk, with time to first token; the log
    line is written even when the model asked for a tool."""

    def __init__(self, messages: list[dict], tools: list[dict] | None = None, max_tokens: int = 1500):
        self.messages, self.tools, self.max_tokens = messages, tools or [], max_tokens
        self.text, self.tool_calls, self.reasoning_details = "", [], None
        self.ttft_ms: int | None = None
        self.tokens_in = self.tokens_out = 0
        self.model = offline.MODEL if OFFLINE else CHAT_MODEL

    def __iter__(self):
        t0 = time.perf_counter()
        parts: dict[int, dict] = {}
        for delta, usage in self._chunks():
            if usage:                                              # OpenRouter: the last chunk
                self.tokens_in = int(usage.get("prompt_tokens", 0))
                self.tokens_out = int(usage.get("completion_tokens", 0))
            if not delta:
                continue
            if delta.get("reasoning_details"):
                self.reasoning_details = (self.reasoning_details or []) + delta["reasoning_details"]
            for tc in delta.get("tool_calls") or []:              # fragments, keyed by index
                p = parts.setdefault(tc.get("index", 0), {"id": "", "name": "", "arguments": ""})
                p["id"] = tc.get("id") or p["id"]
                fn = tc.get("function") or {}
                p["name"] = fn.get("name") or p["name"]
                p["arguments"] += fn.get("arguments") or ""
            if delta.get("content"):
                if self.ttft_ms is None:
                    self.ttft_ms = _ms(t0)                         # time to first token: the UX number
                self.text += delta["content"]
                yield delta["content"]
        self.tool_calls = [{**parts[i], "arguments": parts[i]["arguments"] or "{}"} for i in sorted(parts)]
        log_usage(self.model, self.tokens_in, self.tokens_out, _ms(t0), kind="stream", ttft_ms=self.ttft_ms)

    def _chunks(self):
        if OFFLINE:
            yield from offline.stream(self.messages, self.tools)
            return
        body = {"model": CHAT_MODEL, "messages": self.messages, "stream": True, "temperature": 0,
                "max_tokens": self.max_tokens, **extras(CHAT_PATH, streaming=True)}
        if self.tools:
            body.update(tools=self.tools, tool_choice="auto")
        with httpx.stream("POST", endpoint(CHAT_PATH, "chat/completions"), headers={"Authorization": f"Bearer {_key(CHAT_PATH)}"},
                          json=body, timeout=60) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if not line.startswith("data: ") or line == "data: [DONE]":
                    continue                                       # SSE comments keep the connection alive
                chunk = json.loads(line[6:])
                if chunk.get("model"):
                    self.model = chunk["model"]
                choices = chunk.get("choices") or []
                yield (choices[0].get("delta") if choices else None), chunk.get("usage")


def stream(messages: list[dict], tools: list[dict] | None = None) -> Stream:
    return Stream(messages, tools)
