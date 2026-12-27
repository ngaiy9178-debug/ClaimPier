"""Small deterministic BM25 index with citation-aware and global retrieval."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from .schema import MAX_PASSAGES, InputError, Source
from .text import Claim, Span, clean, sentences, tokens


@dataclass(frozen=True)
class Passage:
    source: Source
    text: str
    span: Span


@dataclass(frozen=True)
class Candidate:
    passage: Passage
    bm25: float
    overlap: float


def passages(source: Source):
    for start, end in sentences(source.text):
        # Preserve offsets. For long unpunctuated OCR lines make overlapping windows.
        while end - start > 480:
            stop = max(source.text.rfind(" ", start + 300, start + 480), start + 300)
            if stop == start + 300:
                stop = start + 480
            yield Passage(source, source.text[start:stop], Span(start, stop))
            start = stop - 64
        yield Passage(source, source.text[start:end], Span(start, end))


class Index:
    def __init__(self, sources: tuple[Source, ...]) -> None:
        self.rows = []
        self.terms = []
        self.lengths = []
        frequency: Counter[str] = Counter()
        for source in sources:
            for passage in passages(source):
                words = tokens(clean(passage.text))
                if not words:
                    continue
                counts = Counter(words)
                frequency.update(counts.keys())
                self.rows.append(passage)
                self.terms.append(counts)
                self.lengths.append(len(words))
                if len(self.rows) > MAX_PASSAGES:
                    raise InputError(f"Too many source passages (limit {MAX_PASSAGES})")
        self.idf = {
            word: math.log1p((len(self.rows) - df + 0.5) / (df + 0.5))
            for word, df in frequency.items()
        }
        self.mean = sum(self.lengths) / max(len(self.rows), 1) or 1

    def search(self, claim: Claim, top_k: int) -> list[Candidate]:
        terms = set(tokens(claim.text))
        ranked = []
        for row, counts, length in zip(self.rows, self.terms, self.lengths, strict=True):
            common = sorted(terms.intersection(counts))
            norm = 1.2 * (0.25 + 0.75 * length / self.mean)
            score = sum(
                self.idf[word] * counts[word] * 2.2 / (counts[word] + norm) for word in common
            )
            overlap = len(common) / max(1, len(terms))
            ranked.append(Candidate(row, score, overlap))
        ranked.sort(key=lambda c: -c.bm25)
        # Search the entire corpus even if references exist. Add the best sentence
        # of every cited source, so a bad citation never hides a good one.
        result = ranked[:top_k]
        missing = set(claim.refs) - {c.passage.source.id for c in result}
        for candidate in ranked[top_k:]:
            if candidate.passage.source.id in missing:
                result.append(candidate)
                missing.remove(candidate.passage.source.id)
            if not missing:
                break
        return result
