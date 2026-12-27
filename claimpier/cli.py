"""Command line entry points. stdout is reserved for reports."""

from __future__ import annotations

import argparse
import html
import json
import re
import sys
from collections import Counter
from contextlib import nullcontext
from pathlib import Path

from . import __version__
from .audit import Auditor
from .model import BACKENDS, DEFAULT_MODEL, MODELS, ModelError, download, verify
from .schema import MAX_REQUEST, InputError


def _safe(value: str) -> str:
    value = " ".join(value.split())
    return re.sub(r"([\\\x60*_{}\[\]()#+.!|~>-])", r"\\\1", html.escape(value, quote=False))


def markdown(report: dict) -> str:
    summary = report["summary"]
    lines = [
        "# ClaimPier · Evidence audit",
        "",
        f"Model: {_safe(report['engine']['name'])} · {summary['total']} claims · "
        f"{summary['verified']} verified · {summary['needs_review']} need review",
        "",
        "The labels are relative to the supplied sources. Review the evidence before acting.",
    ]
    for row in report["claims"]:
        refs = ", ".join(row["citations"]) or "—"
        lines.extend(
            [
                "",
                f"## {row['id']}. {row['verdict']} · {row['attribution']}",
                "",
                _safe(row["text"]),
                "",
                f"References: {_safe(refs)}",
            ]
        )
        if row["suggestion"]:
            lines.append(f"Suggested reference: {_safe(row['suggestion'])}")
        for index, item in enumerate(row["evidence"]):
            if index and item["relation"] == "insufficient" and not item["cited"]:
                continue
            span = item["span"]
            lines.extend(
                [
                    "",
                    f"- {_safe(item['source_id'])} · {_safe(item['title'])} "
                    f"({span[0]}–{span[1]}) · {item['relation']} ({item['reason']})",
                    "",
                    f"  > {_safe(item['quote'])}",
                ]
            )
    return "\n".join(lines) + "\n"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="claimpier", description="Local RAG citation audits")
    parser.add_argument("--version", action="version", version=f"ClaimPier {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, description in (
        ("fetch", "Download a pinned model"),
        ("verify", "Check local weights"),
    ):
        sub = commands.add_parser(name, help=description)
        sub.add_argument("--model", choices=MODELS, default=DEFAULT_MODEL)
    for name, description in (
        ("serve", "Start the local workbench and JSON API"),
        ("audit", "Check one JSON case"),
        ("batch", "Check a JSONL file, one report per non-empty line"),
    ):
        sub = commands.add_parser(name, help=description)
        sub.add_argument("--model", choices=BACKENDS, default=DEFAULT_MODEL)
        sub.add_argument("--top-k", type=int, choices=range(1, 13), default=5, metavar="1..12")
        if name == "serve":
            sub.add_argument("--port", type=int, default=8765)
            sub.add_argument("--open", action="store_true", help="Open in the default browser")
            continue
        sub.add_argument("file", nargs="?", default="-", help="Read from stdin with - (default)")
        sub.add_argument("--strict", action="store_true", help="Exit 1 if any claim needs review")
        if name == "audit":
            sub.add_argument("--format", choices=("json", "markdown"), default="json")
    return parser


def _decode(line: bytes) -> dict:
    if len(line) > MAX_REQUEST:
        raise InputError(f"Case exceeds {MAX_REQUEST} bytes")
    try:
        return json.loads(line.decode("utf-8-sig"))
    except (ValueError, RecursionError) as exc:
        raise InputError("Expected valid UTF-8 JSON") from exc


def _evaluate(args: argparse.Namespace, auditor: Auditor) -> int:
    totals: Counter[str] = Counter()
    with (
        nullcontext(sys.stdin.buffer) if args.file == "-" else Path(args.file).open("rb")
    ) as handle:
        if args.command == "audit":
            report = auditor.audit(_decode(handle.read(MAX_REQUEST + 1)))
            if args.format == "markdown":
                print(markdown(report), end="")
            else:
                print(json.dumps(report, ensure_ascii=False, indent=2))
            totals.update(report["summary"])
        else:
            line_no = cases = 0
            while line := handle.readline(MAX_REQUEST + 1):
                line_no += 1
                if not line.strip() and len(line) <= MAX_REQUEST:
                    continue
                try:
                    report = auditor.audit(_decode(line))
                except InputError as exc:
                    raise InputError(f"line {line_no}: {exc}") from exc
                totals.update(report["summary"])
                cases += 1
                print(json.dumps({"line": line_no, **report}, ensure_ascii=False), flush=True)
            if not cases:
                raise InputError("No cases in JSONL input")
            print(json.dumps({"cases": cases, **totals}), file=sys.stderr)
    return int(args.strict and totals["needs_review"] > 0)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        if args.command == "fetch":
            download(args.model)
            return 0
        if args.command == "verify":
            if not verify(args.model):
                raise ModelError(
                    f"Missing or invalid weights. Run: claimpier fetch --model {args.model}"
                )
            print(f"Verified {args.model}: {MODELS[args.model].revision}")
            return 0
        auditor = Auditor(args.model, top_k=args.top_k)
        if args.command == "serve":
            from .server import serve

            serve(auditor, args.port, args.open)
            return 0
        return _evaluate(args, auditor)
    except (ModelError, ValueError, OSError, OverflowError) as exc:
        print(f"claimpier: {exc}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        return 130
