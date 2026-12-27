"""Grounding and attribution are independent decisions, with inspectable evidence."""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import asdict
from typing import Any

from .model import DEFAULT_MODEL, Scorer, Scores, load_scorer
from .retrieval import Candidate, Index
from .schema import InputError, validate
from .text import Claim, clean, number_template, numbers, parse_claims, surface

VERDICTS = ("supported", "contradicted", "insufficient", "disputed")
ATTRIBUTIONS = ("verified", "misattributed", "partial", "unknown", "uncited", "unverified")
ENTAILMENT = 0.80
CONTRADICTION = 0.78
# A different lower bound is not necessarily an incompatible claim.
_BOUND = re.compile(
    r"[<>~≈≤≥]|至少|至多|超[过過]|不少[于於]|以上|以下|大概|最多|最低|不足|不到"
    r"|(?<![预預合契签簽租节節解违違履相])[约約]"
    r"|\b(?:at least|at most|up to|over|under|more|less|about|around|roughly|minimum|maximum)\b",
    re.I,
)
_NUMBERED_SUBJECT = re.compile(
    r"^(?:the\s+)?(?:route|gate|bus|line|unit|version|building|chapter|plan|room|day|page|team|model)\s*\d"
    r"|^\d+\s*(?:号|號|路|月|日|年)|^(?:第|版本|[线線]路|房[间間])\s*\d"
    r"|\b(?:version|v)\s*\d",
    re.I,
)


# A high NLI score can miss a one-word substitution (e.g. north vs south).
# This veto requires an otherwise identical context. It cannot prove a conflict.
_ANCHOR = re.compile(
    r"\b(?:north|south|east|west|left|right|above|below|upstairs|downstairs|inside|outside"
    r"|open|closed|before|after|on|off|enabled|disabled|public|private"
    r"|monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b"
    r"|(?:星期|周|週)[一二三四五六日天]|[东東南西北上下左右前后後内內外]"
    r"|开启|開啟|关闭|關閉|[启啟]用|禁用|公[开開]|私有"
)

# Only an explicit count of one in an otherwise identical schedule qualifies.
_INTERVAL = re.compile(
    r"\bonce (?:a|an|per|each|every) (day|week|month|quarter|year)\b"
    r"|每[個个]?(天|日|週|周|星期|月|季|年)(?=.{0,16}?(?<![\d十百千萬万零])[一1]\s*次)"
)
_INTERVAL_ALIAS = {
    "天": "day",
    "日": "day",
    "週": "week",
    "周": "week",
    "星期": "week",
    "月": "month",
    "季": "quarter",
    "年": "year",
}
_NON_SCHEDULE = re.compile(
    r"\b(?:can|could|may|might|not|never|only|up to|at least|at most)\b|可|能|不|無須|无需|至[少多]"
)

# Distinct document operations are easy for an NLI model to conflate.
# Their presence can veto a positive prediction, never establish a contradiction.
_OPERATIONS = tuple(
    re.compile(pattern)
    for pattern in (
        r"\b(?:edit(?:s|ed|ing)?|modif(?:y|ies|ied|ying))\b|編輯|编辑|修改",
        r"\b(?:export|download)(?:s|ed|ing)?\b|匯出|导出|下載|下载",
        r"\b(?:import|upload)(?:s|ed|ing)?\b|匯入|导入|上傳|上传",
        r"\b(?:delet|remov)(?:e|es|ed|ing)\b|刪除|删除|移除",
        r"\bshar(?:e|es|ed|ing)\b|分享|共享",
        r"\b(?:view|read)(?:s|ing)?\b|檢視|查看|阅读|閱讀",
    )
)


def _changed_interval(left: str, right: str) -> bool:
    a, b = _INTERVAL.search(left), _INTERVAL.search(right)
    if not a or not b or _NON_SCHEDULE.search(left + " " + right):
        return False
    x, y = a[1] or a[2], b[1] or b[2]
    return (
        _INTERVAL_ALIAS.get(x, x) != _INTERVAL_ALIAS.get(y, y)
        and left[: a.start()] == right[: b.start()]
        and left[a.end() :] == right[b.end() :]
    )


def _different_operations(left: str, right: str) -> bool:
    actions = {op for op in _OPERATIONS if op.search(left)}
    available = {op for op in _OPERATIONS if op.search(right)}
    return bool(actions and available) and actions.isdisjoint(available)


def _decide(
    text: str, quote: str, scores: Scores | None, overlap: float, has_model: bool
) -> tuple[str, str]:
    left, right = surface(text), surface(quote)
    if left == right:
        return "supported", "exact"
    if _changed_interval(left, right) and not _BOUND.search(left + " " + right):
        return "contradicted", "frequency_change"
    claimed, observed = numbers(text), numbers(quote)
    novel = Counter(claimed) - Counter(observed)
    if (
        len(claimed) == len(observed) == 1
        and novel
        and number_template(text) == number_template(quote)
        and len(number_template(text)) >= 4
        and not _BOUND.search(text + " " + quote)
        and not _NUMBERED_SUBJECT.search(text)
        and claimed[0].endswith("%") == observed[0].endswith("%")
    ):
        return "contradicted", "numeric_change"
    if scores is None:
        return "insufficient", "too_long" if has_model else "rules_only"
    # An NLI classifier can be confident about unrelated sentences. Require
    # topical overlap for conflicts. Very strong entailment permits paraphrase.
    if scores.contradiction >= CONTRADICTION and (
        overlap >= 0.4 or (scores.contradiction >= 0.95 and overlap >= 0.2)
    ):
        return "contradicted", "nli"
    if scores.entailment >= ENTAILMENT:
        if novel:
            return "insufficient", "new_number"
        if _different_operations(left, right):
            return "insufficient", "changed_operation"
        if _ANCHOR.sub("\x00", left) == _ANCHOR.sub("\x00", right):
            return "insufficient", "changed_anchor"
        if overlap >= 0.15 or scores.entailment >= 0.95:
            return "supported", "nli"
        return "insufficient", "low_overlap"
    if scores.contradiction >= CONTRADICTION:
        return "insufficient", "low_overlap"
    return "insufficient", "uncertain"


def _evidence(claim: Claim, candidate: Candidate, scorer: Scorer | None) -> dict[str, Any]:
    row = candidate.passage
    premise = clean(row.text)
    scores = scorer.predict(premise, claim.text) if scorer is not None else None
    relation, reason = _decide(claim.text, premise, scores, candidate.overlap, scorer is not None)
    return {
        "source_id": row.source.id,
        "title": row.source.title,
        "span": list(row.span),
        "quote": row.text,
        "cited": row.source.id in claim.refs,
        "relation": relation,
        "reason": reason,
        "scores": {k: round(v, 6) for k, v in asdict(scores).items()} if scores else None,
        "bm25": round(candidate.bm25, 6),
        "overlap": round(candidate.overlap, 4),
        "new_numbers": list((Counter(numbers(claim.text)) - Counter(numbers(premise))).elements()),
    }


def _attribution(claim: Claim, unknown: list[str], support: set[str], verdict: str) -> str:
    if not claim.refs:
        return "uncited"
    if unknown:
        return "unknown"
    if verdict != "supported":
        return "unverified"
    if set(claim.refs) <= support:
        return "verified"
    if support.intersection(claim.refs):
        return "partial"
    return "misattributed"


def _rank(item: dict) -> tuple:
    scores = item["scores"] or {}
    return (
        item["relation"] == "insufficient",
        not item["cited"],
        item["reason"] not in {"exact", "numeric_change", "frequency_change"},
        -max(scores.get("entailment", 0), scores.get("contradiction", 0))
        if item["relation"] != "insufficient"
        else 0,
        -item["bm25"],
    )


class Auditor:
    """Reuse a loaded model when checking many answers."""

    def __init__(self, model: str = DEFAULT_MODEL, *, top_k: int = 5) -> None:
        self.scorer = load_scorer(model)
        self.top_k = top_k

    def audit(self, case: dict) -> dict:
        return audit(case, scorer=self.scorer, top_k=self.top_k)


def audit(payload: dict, *, scorer: Scorer | None, top_k: int = 5) -> dict:
    """An explicit None selects the conservative rules baseline. No network I/O."""
    if type(top_k) is not int or not 1 <= top_k <= 12:
        raise InputError("top_k must be an integer from 1 to 12")
    case = validate(payload)
    claims = parse_claims(case.answer)
    index = Index(case.sources)
    known = {s.id for s in case.sources}
    results = []
    for cid, claim in enumerate(claims, 1):
        candidates = index.search(claim, top_k)
        evidence = sorted(
            (_evidence(claim, c, scorer) for c in candidates),
            key=_rank,
        )
        support = {e["source_id"] for e in evidence if e["relation"] == "supported"}
        conflict = any(e["relation"] == "contradicted" for e in evidence)
        if support and conflict:
            verdict = "disputed"
        elif support:
            verdict = "supported"
        elif conflict:
            verdict = "contradicted"
        else:
            verdict = "insufficient"
        unknown = [ref for ref in claim.refs if ref not in known]
        status = _attribution(claim, unknown, support, verdict)
        # Never suggest a single replacement for a multi-reference or disputed claim.
        suggestion = None
        if (
            verdict == "supported"
            and len(support) == 1
            and len(claim.refs) <= 1
            and len(claim.markers) <= 1
            and status in {"misattributed", "uncited", "unknown"}
        ):
            suggestion = next(iter(support))
        results.append(
            {
                "id": cid,
                "text": claim.text,
                "span": list(claim.span),
                "markers": [list(m) for m in claim.markers],
                "citations": list(claim.refs),
                "unknown_refs": unknown,
                "unsupported_refs": [r for r in claim.refs if r not in support and r in known],
                "verdict": verdict,
                "attribution": status,
                "suggestion": suggestion,
                "evidence": evidence,
            }
        )

    counts = Counter(c["verdict"] for c in results)
    verified = sum(c["attribution"] == "verified" for c in results)
    return {
        "schema_version": 1,
        "engine": {
            "name": scorer.name if scorer is not None else "rules",
            "revision": scorer.revision if scorer is not None else None,
            "top_k": top_k,
            "entailment_threshold": ENTAILMENT,
            "contradiction_threshold": CONTRADICTION,
            "passages": len(index.rows),
        },
        "summary": {
            "total": len(results),
            **{label: counts[label] for label in VERDICTS},
            "verified": verified,
            "needs_review": len(results) - verified,
            "citation_issues": sum(
                c["attribution"] in {"misattributed", "unknown", "partial", "uncited"}
                for c in results
            ),
        },
        "claims": results,
    }
