"""End-to-end diagnostics for retrieval, verdicts and attribution."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from claimpier import Auditor
from claimpier.audit import ATTRIBUTIONS, VERDICTS
from claimpier.model import BACKENDS, DEFAULT_MODEL

DEFAULT_DATA = Path(__file__).with_suffix(".jsonl")


def evaluate(model: str, top_k: int, path: Path = DEFAULT_DATA) -> dict:
    engine = Auditor(model, top_k=top_k)
    totals = Counter()
    details = []
    seen = set()
    for index, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
        if not line.strip():
            continue
        data = json.loads(line)
        if not isinstance(data.get("id"), str) or not data["id"] or data["id"] in seen:
            raise ValueError(f"Line {index} requires a unique case ID")
        seen.add(data["id"])
        result = engine.audit({"answer": data["answer"], "sources": data["sources"]})
        if len(data["expected"]) != len(result["claims"]):
            raise ValueError(f"Line {index} requires one expected result per parsed sentence")
        known = {s["id"] for s in data["sources"]}
        totals["cases"] += 1
        for expected, claim in zip(data["expected"], result["claims"], strict=True):
            if (
                expected["verdict"] not in VERDICTS
                or expected["attribution"] not in ATTRIBUTIONS
                or (expected["evidence"] is not None and expected["evidence"] not in known)
            ):
                raise ValueError(
                    f"Line {index}, claim {claim['id']} has invalid labels or evidence"
                )
            totals["claims"] += 1
            sources = {item["source_id"] for item in claim["evidence"]}
            ref = expected["evidence"]
            if ref:
                totals["with_evidence"] += 1
                totals["source_retrieved"] += ref in sources
            verdict = claim["verdict"] == expected["verdict"]
            attribution = claim["attribution"] == expected["attribution"]
            totals["verdict_correct"] += verdict
            totals["attribution_correct"] += attribution
            totals["both_correct"] += verdict and attribution
            totals["false_verified"] += (
                claim["attribution"] == "verified" and expected["attribution"] != "verified"
            )
            details.append(
                {
                    "case": data["id"],
                    "claim": claim["id"],
                    "expected": expected,
                    "predicted": {"verdict": claim["verdict"], "attribution": claim["attribution"]},
                    "source_ids": sorted(sources),
                }
            )
    if not details:
        raise ValueError("No labeled answers found")
    return {"model": model, "top_k": top_k, "summary": dict(totals), "rows": details}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=BACKENDS, default=DEFAULT_MODEL)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--input", type=Path, default=DEFAULT_DATA, help="Labeled JSONL cases")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = evaluate(args.model, args.top_k, args.input)
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report["summary"], indent=2))
