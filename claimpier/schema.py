"""The same strict input contract is used by the CLI, HTTP server and Python API."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

MAX_ANSWER = 12_000
MAX_SOURCES = 40
MAX_SOURCE_CHARS = 150_000
MAX_CLAIMS = 64
MAX_CITATIONS = 8
MAX_PASSAGES = 2000
MAX_REQUEST = 1_500_000
ID = r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,39}"


class InputError(ValueError):
    """Human-readable, safe to show in the workbench."""


@dataclass(frozen=True)
class Source:
    id: str
    title: str
    text: str


@dataclass(frozen=True)
class Case:
    answer: str
    sources: tuple[Source, ...]


def _text(value: Any, label: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise InputError(f"{label} must be a non-empty string")
    if len(value) > limit:
        raise InputError(f"{label} exceeds {limit} characters")
    if re.search(r"[\x00\ud800-\udfff]", value):
        raise InputError(f"{label} contains invalid characters")
    return value


def validate(payload: Any) -> Case:
    if not isinstance(payload, dict):
        raise InputError("Expected a JSON object with answer and sources")
    answer = _text(payload.get("answer"), "answer", MAX_ANSWER)
    sources = payload.get("sources")
    if not isinstance(sources, list) or not 1 <= len(sources) <= MAX_SOURCES:
        raise InputError(f"Provide 1 to {MAX_SOURCES} sources")
    seen: set[str] = set()
    result = []
    total = 0
    for i, item in enumerate(sources):
        field = f"sources[{i}]"
        if not isinstance(item, dict):
            raise InputError(f"{field} must be an object")
        sid = item.get("id")
        if not isinstance(sid, str) or not re.fullmatch(ID, sid):
            raise InputError(f"{field}.id must match {ID}")
        if sid in seen:
            raise InputError(f"Duplicate source ID: {sid}")
        seen.add(sid)
        text = _text(item.get("text"), f"{field}.text", MAX_SOURCE_CHARS)
        total += len(text)
        if total > MAX_SOURCE_CHARS:
            raise InputError(f"Combined source text exceeds {MAX_SOURCE_CHARS} characters")
        title = _text(item.get("title", sid), f"{field}.title", 160)
        result.append(Source(sid, title, text))
    return Case(answer, tuple(result))
