"""Portable Core (Lab 11): the one table that knows who we rent models from.

From Lab-11/templates/providers_starter.py. Every model name and supplier address in CourseMate lives
here; the rest of the code asks for a PATH by name ("cheap", "backup", "judge", "embed") and never
learns which company answers. tests/test_seam.py fails the build if a name turns up anywhere else.

    PROVIDERS   supplier name -> (base URL, the NAME of the environment variable that holds its key)
    PATHS       path name     -> (supplier name, model name)
    DEFAULT     the path every chat, grounded answer and photo uses unless told otherwise. One setting
                moves the whole product:  COURSEMATE_PATH=direct uvicorn src.app:app
    PRICES      USD per million tokens (in, out), with the date they were read
    where()     path name -> (URL, key, model). Only src/llm.py calls it.

Every supplier here speaks the OpenAI-compatible chat format, so one adapter (src/llm.py) talks to both.
Compatible is not identical: src/llm.py sends each supplier its own name for "think a little" and
"count my tokens" (Lab-11/resources/compatible-is-not-identical.md).
"""
from __future__ import annotations

import os

PROVIDERS = {
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY"),
    "google": ("https://generativelanguage.googleapis.com/v1beta/openai", "GEMINI_API_KEY"),   # the maker, no gateway
}

PATHS = {
    "cheap": ("openrouter", "google/gemini-3.8-flash"),            # the default since Week 2
    "backup": ("openrouter", "anthropic/claude-haiku-5.5"),        # Week 8: another family, second in the chain
    "direct": ("google", "gemini-3.8-flash"),                      # Lab 11: the same model without the gateway
    "open-hosted": ("openrouter", "openai/gpt-oss-20b"),           # Lab 11: an open model, rented by the token
    "judge": ("openrouter", "anthropic/claude-haiku-5.5"),         # Week 9: never the family that answers
    "embed": ("openrouter", "openai/text-embedding-3-small"),      # Week 4: retrieval vectors
}

PATH_VARIABLE = "COURSEMATE_PATH"
DEFAULT = os.environ.get(PATH_VARIABLE, "cheap")
EMBED = "embed"                                 # the index must be rebuilt if this path's model changes

# USD per million tokens (input, output), from the course's price table for the Week 11 lecture
# (Lab-11/templates/providers_starter.py), which read the price pages on 8 December 2026.
# gemini-3.8-flash is promotional until 2027, then 1.50 / 7.50. Re-check before quoting a cost.
PRICES = {
    "google/gemini-3.8-flash": (0.75, 3.75),
    "gemini-3.8-flash": (0.75, 3.75),                    # Google's own price page, same figures
    "anthropic/claude-haiku-5.5": (0.10, 0.50),
    "openai/gpt-oss-20b": (0.017, 0.085),
    "openai/text-embedding-3-small": (0.02, 0.0),
}
PRICES_CHECKED = "2026-12-08"


def where(path: str | None = None) -> tuple[str, str, str]:
    """The URL, the key and the model for one path. A path that is not in PATHS is a KeyError: good."""
    provider, model = PATHS[path or DEFAULT]
    url, key_name = PROVIDERS[provider]
    return url, os.environ.get(key_name, "") if key_name else "none", model


def supplier(path: str | None = None) -> str:
    return PATHS[path or DEFAULT][0]


def key_name(path: str | None = None) -> str | None:
    """The name of the variable a path needs, for a clear error message. Never its value."""
    return PROVIDERS[PATHS[path or DEFAULT][0]][1]
