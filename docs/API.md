# Integration reference

The Python API, CLI and local HTTP endpoint accept the same case object. All examples use fictional content.

## Case

Save this as `case.json` in UTF-8.

```json
{
  "answer": "Maps can be exported [2].",
  "sources": [
    {"id": "1", "title": "Manual", "text": "Maps can be exported."},
    {"id": "2", "title": "Pricing", "text": "The trial lasts 30 days."}
  ]
}
```

| Field | Type | Contract |
| --- | --- | --- |
| `answer` | string | Non-empty. Up to 12,000 Unicode code points and 64 parsed sentences. |
| `sources` | array | 1–40 source objects. Up to 150,000 code points in source text and 2,000 indexable passages total. |
| `id` | string | Unique, case-sensitive. Matches `[A-Za-z0-9][A-Za-z0-9_.:-]{0,39}`. |
| `title` | string | Optional. Defaults to the ID. Up to 160 code points. |
| `text` | string | Non-empty source content. A URL is interpreted as plain text and is never fetched. |

Use `[id]`, `[id1, id2]`, `[id1][id2]`, `[^id]` or `【id】`. Place markers before or immediately after terminal punctuation. A citation after punctuation on the same line is associated with the previous sentence. Eight distinct IDs are allowed per claim. A range such as `[1-3]` refers to a single ID.

## Python

```python
import json
from pathlib import Path
from claimpier import Auditor

case = json.loads(Path("case.json").read_text(encoding="utf-8"))
auditor = Auditor(model="deberta", top_k=5)
report = auditor.audit(case)
for claim in report["claims"]:
    print(claim["verdict"], claim["attribution"], claim["suggestion"])
    for item in claim["evidence"]:
        source = next(s for s in case["sources"] if s["id"] == item["source_id"])
        start, end = item["span"]
        assert source["text"][start:end] == item["quote"]
```

A missing or corrupted local model raises `claimpier.ModelError`. Invalid case data raises `claimpier.InputError`. Reuse an `Auditor` instance to avoid reloading the weights between requests.

### Custom scorer

The low-level `audit(case, scorer=..., top_k=5)` accepts a [scorer](../claimpier/model.py) with a name, a revision and a `predict(premise, hypothesis)` method. Pass `None` explicitly to disable inference. Adapters see the original text. Keep them local if the inputs must remain private.

```python
from claimpier import LocalNLI, audit

model = LocalNLI("deberta", threads=2)
report = audit(case, scorer=model, top_k=3)
```

A scorer returns `Scores(entailment, neutral, contradiction)` on a probability scale or `None` to abstain on oversized input. The first argument is always source text. The second is the claim with markers removed. The three values should be finite, non-negative and sum to one.

## CLI

```sh
claimpier --version
claimpier fetch
claimpier verify
claimpier audit case.json
claimpier audit case.json --format markdown
claimpier audit case.json --model rules --top-k 3
claimpier batch examples/batch.jsonl --strict > reports.jsonl
claimpier serve --port 8765 --open
```

Use `python -m claimpier` in place of `claimpier` when running from a checkout. Omit the input path or use `-` to read standard input.

- `audit` prints one JSON object by default. `--format markdown` produces a shorter review document.
- `batch` reads one object per non-empty line and emits a compact report per line with its one-based `line` number. Aggregate counts go to stderr. A malformed case stops the CLI with its line number and exit code 2. Earlier reports may have been written.
- `--strict` returns 1 if a claim has any attribution other than `verified`. The default successful run returns 0 even if review is needed.
- `--top-k` accepts 1–12. Additional cited passages can make the returned evidence list longer.
- File, stdin and HTTP cases are limited to 1,500,000 bytes each. The browser batch UI limits a file to 10 MB and 50 non-empty lines. It labels errors per row and continues.

## HTTP

The server binds to IPv4 loopback. Start one process per model. Use port 0 for an available port and read its URL from stdout. Paths below assume the default port.

```sh
curl http://127.0.0.1:8765/api/health
curl -H "Content-Type: application/json" --data-binary "@case.json" http://127.0.0.1:8765/api/audit
```

In Windows PowerShell, use `curl.exe`. The health response contains `version`, `model`, `revision` and `top_k`. POST the case directly to `/api/audit`. One audit can be active at a time. It has no public authentication layer and should stay on a trusted device.

| HTTP status | Meaning |
| --- | --- |
| 200 | Service information or a complete report |
| 400 / 411 / 413 / 415 | Invalid JSON, absent content length, oversized body or wrong media type |
| 403 / 404 | Host or origin rejected, or unknown route |
| 422 | Invalid case or claim limits exceeded |
| 429 | Another audit is already running |
| 500 | Model failure |

## Report v1

A report contains `schema_version`, `engine`, `summary` and `claims`. `engine` identifies the scorer, pinned model revision, retrieval depth, thresholds and number of indexed passages.

- `summary.total` counts sentences. The four verdict counts partition this total. `verified + needs_review = total`. `citation_issues` counts misattributed, unknown, partial or missing references. It can overlap verdict counts.
- Each claim includes `id`, `text`, `span`, `markers`, `citations`, `unknown_refs`, `unsupported_refs`, `verdict`, `attribution`, `suggestion` and `evidence`. Only a unique, unambiguous candidate yields a suggestion. [Decision rules](METHOD.md)
- Evidence rows contain `source_id`, `title`, `quote`, `span`, `cited`, `relation`, `reason`, `scores`, `bm25`, `overlap` and `new_numbers`. Scores are null when inference was skipped. BM25 ranking scores are query-dependent.
- All offsets are zero-based, half-open Unicode code-point indices. Claims and markers index the original answer. Evidence spans index their source. In JavaScript use `Array.from(text).slice(start, end).join('')` to preserve non-BMP characters.

The application does not retain a document store. Reports can contain excerpts, so handle them with the same care as the source material.
