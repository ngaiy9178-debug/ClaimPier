"""Sentence and citation spans. Offsets are half-open Python Unicode code points."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass
from typing import NamedTuple

from .schema import ID, MAX_CITATIONS, MAX_CLAIMS, InputError

_ID_LIST = rf"{ID}(?:[ \t]*[,，、][ \t]*{ID})*"
_REFERENCE = re.compile(rf"(?:\[[ \t]*\^?({_ID_LIST})[ \t]*\](?!\()|【[ \t]*({_ID_LIST})[ \t]*】)")
_BULLET = re.compile(r"^\s*(?:(?:[-*+•]|\d+[.)])\s+|#{1,6}\s+)")
_END = "。？！!?\n\r；;"
_CLOSING = "\"'’”」』》）)"
_SHORT_FORM = re.compile(
    r"(?:\b(?:mr|mrs|dr|prof|ms|vs|e\.g|i\.e|approx)|(?:\b[a-z]\.)+[a-z])\.$", re.I
)
_SPACE = re.compile(r"[ \t]*")
_CJK = re.compile(r"[\u3400-\u9fff\uf900-\ufaff\u3040-\u30ff\uac00-\ud7af]+")
_TOKENS = re.compile(r"\d+(?:\.\d+)?%?|[^\W\d_]+", re.UNICODE)
_NUMBER = re.compile(r"(?<!\d)[+-]?\d+(?:\.\d+)?(?:\s*%)?")
_STOP = set(
    [
        "a",
        "an",
        "the",
        "to",
        "is",
        "are",
        "for",
        "of",
        "it",
        "in",
        "on",
        "at",
        "by",
        "and",
        "from",
        "as",
        "be",
        "its",
        "that",
        "this",
        "was",
        "were",
        "with",
    ]
)


class Span(NamedTuple):
    start: int
    end: int


@dataclass(frozen=True)
class Claim:
    text: str
    span: Span
    refs: tuple[str, ...]
    markers: tuple[Span, ...]


def _terminal(text: str, i: int) -> bool:
    if text[i] in _END:
        return True
    if text[i] != ".":
        return False
    if i + 1 < len(text) and not (text[i + 1].isspace() or text[i + 1] in _CLOSING + "[【"):
        return False
    if (
        i > 0
        and text[i - 1].isdigit()
        and not text[text.rfind("\n", 0, i) + 1 : i].strip().strip("0123456789")
    ):
        # A numbered list prefix is not a complete sentence.
        return False
    return not _SHORT_FORM.search(text[max(0, i - 14) : i + 1])


def sentences(text: str, *, answer: bool = False) -> Iterator[Span]:
    """Retain punctuation and attach trailing references, even when after a period."""
    start = i = 0
    while i < len(text):
        if not _terminal(text, i):
            i += 1
            continue
        last = text[i]
        i += 1
        while i < len(text) and text[i] in "。？！?!." + _CLOSING:
            i += 1
        if answer and last not in "\n\r":
            while ref := _REFERENCE.match(text, _SPACE.match(text, i).end()):
                i = ref.end()
                while i < len(text) and text[i] in "。？！?!.":
                    i += 1
        end = i
        while start < end and text[start].isspace():
            start += 1
        while end > start and text[end - 1].isspace():
            end -= 1
        if end > start:
            yield Span(start, end)
        start = i
    while start < len(text) and text[start].isspace():
        start += 1
    if start < len(text):
        yield Span(start, len(text.rstrip()))


def clean(text: str) -> str:
    return re.sub(r"\s+([.?!,，。！？、；;])", r"\1", _BULLET.sub("", text).strip())


def parse_claims(answer: str) -> list[Claim]:
    claims = []
    for span in sentences(answer, answer=True):
        raw = answer[span.start : span.end]
        markers, ids = [], []
        for match in _REFERENCE.finditer(raw):
            markers.append(Span(span.start + match.start(), span.start + match.end()))
            ids.extend(value.strip() for value in re.split("[,，、]", match[1] or match[2]))
        text = clean(_REFERENCE.sub("", raw))
        if not any(c.isalnum() for c in text):
            continue
        refs = tuple(dict.fromkeys(ids))
        if len(refs) > MAX_CITATIONS:
            raise InputError(f"A claim may cite at most {MAX_CITATIONS} different sources")
        claims.append(Claim(text, span, refs, tuple(markers)))
        if len(claims) > MAX_CLAIMS:
            raise InputError(f"Split answers longer than {MAX_CLAIMS} claims")
    if not claims:
        raise InputError("No claim text found in answer")
    return claims


def fold(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold().replace("−", "-")
    return re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", value)


def surface(value: str) -> str:
    """Ignore presentation differences only, not lexical content or numeric signs."""
    return " ".join(fold(clean(value)).split()).rstrip(".。!！?？;；").strip()


def numbers(text: str) -> tuple[str, ...]:
    normalized = []
    for match in _NUMBER.finditer(fold(text)):
        raw = re.sub(r"\s+", "", match[0])
        value = raw.rstrip("%").lstrip("+")
        if "." in value:
            value = value.rstrip("0").rstrip(".")
        normalized.append(value + ("%" if raw.endswith("%") else ""))
    return tuple(normalized)


def number_template(text: str) -> str:
    return re.sub(r"\s+", "", _NUMBER.sub("#", surface(text)))


def tokens(value: str) -> list[str]:
    value = fold(value)
    terms = []
    for run in _CJK.findall(value):
        terms.extend(run[i : i + 2] for i in range(len(run) - 1))
        terms.extend(run)
    for term in _TOKENS.findall(_CJK.sub(" ", value)):
        if term not in _STOP:
            terms.append(term)
    return terms
