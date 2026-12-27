"""Evaluate one-sentence premise/hypothesis pairs with the actual audit pipeline."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from claimpier import Auditor
from claimpier.model import BACKENDS, DEFAULT_MODEL

LABELS = ("supported", "contradicted", "insufficient")


def metrics(rows: list[dict]) -> dict:
    matrix = Counter((r["expected"], r["actual"]) for r in rows)
    stats = {}
    for label in LABELS:
        tp = matrix[label, label]
        actual = sum(matrix[label, other] for other in LABELS)
        predicted = sum(matrix[other, label] for other in LABELS)
        stats[label] = {
            "precision": round(tp / max(1, predicted), 4),
            "recall": round(tp / max(1, actual), 4),
            "f1": round(2 * tp / max(1, actual + predicted), 4),
        }
    return {
        "cases": len(rows),
        "correct": sum(matrix[k, k] for k in LABELS),
        "false_support": sum(matrix[k, "supported"] for k in LABELS[1:]),
        "macro_f1": round(sum(v["f1"] for v in stats.values()) / len(stats), 4),
        "by_label": stats,
        "confusion": [[matrix[a, b] for b in LABELS] for a in LABELS],
    }


def evaluate(model: str, split: str) -> dict:
    auditor = Auditor(model)
    path = Path(__file__).with_name(split + ".jsonl")
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        pair = json.loads(line)
        result = auditor.audit(
            {
                "answer": pair["claim"],
                "sources": [{"id": "1", "text": pair["premise"]}],
            }
        )
        if len(result["claims"]) != 1 or len(result["claims"][0]["evidence"]) != 1:
            raise ValueError(f"{pair['id']} is not a single sentence pair")
        claim = result["claims"][0]
        evidence = claim["evidence"][0]
        rows.append(
            {
                "id": pair["id"],
                "lang": pair["lang"],
                "expected": pair["label"],
                "actual": claim["verdict"],
                "reason": evidence["reason"],
                "scores": evidence["scores"],
            }
        )
    return {
        "model": model,
        "split": split,
        "labels": list(LABELS),
        "all": metrics(rows),
        "en": metrics([r for r in rows if r["lang"] == "en"]),
        "zh": metrics([r for r in rows if r["lang"] == "zh"]),
        "rows": rows,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=BACKENDS, default=DEFAULT_MODEL)
    parser.add_argument("--split", choices=["dev", "check"], default="check")
    parser.add_argument("--output", type=Path, help="JSON output including per-case scores")
    args = parser.parse_args()
    report = evaluate(args.model, args.split)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    for key in ("all", "zh", "en"):
        summary = report[key]
        print(
            f"{key:>3}: {summary['correct']}/{summary['cases']} · "
            f"macro-F1 {summary['macro_f1']:.3f} · false supports {summary['false_support']}"
        )


if __name__ == "__main__":
    main()
