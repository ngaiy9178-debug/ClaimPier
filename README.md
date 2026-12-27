# <img src="claimpier/web/mark.svg" width="35" alt=""> ClaimPier

**Trace each claim in an AI answer back to its source.** ClaimPier checks whether a passage supports a sentence and whether the answer actually cites that passage.

[繁體中文](README.zh-TW.md) · [简体中文](README.zh-CN.md) · [How it works](docs/METHOD.md) · [API](docs/API.md) · [Evaluation](docs/EVALUATION.md) · [Contributing](CONTRIBUTING.md)

A retrieval-augmented generation (RAG) system can give the right answer with the wrong citation. In the [example](examples/tidedb.en.json), the answer cites a pricing page for a license. The license appears in source 3. ClaimPier shows both passages and lets you try the corrected reference.

![Local audit of a fictional database answer. The claim gives 8,000 queries while the manual gives 5,000.](docs/images/audit-en.png)

## Try it

**Windows x64** · If you have the portable release ZIP, extract it and run `Start-ClaimPier.cmd`. It includes the default model. [Windows guide](docs/WINDOWS.md)

**From source** · In a Python 3.10+ virtual environment, run these commands from the repository root.

```sh
python -m pip install .
python -m claimpier fetch
python -m claimpier serve --open
```

The first fetch downloads about 355 MB from Hugging Face and verifies both files. The workbench then runs locally on CPU at `http://127.0.0.1:8765/`. No API key or external inference service is required. Stop with Ctrl+C.

To explore the interface without dependencies or weights, run `python -m claimpier serve --model rules --open` from the checkout. This mode uses text matching and limited checks on numbers and schedules.

## What the report tells you

| Question | Example | What to inspect |
| --- | --- | --- |
| Does the source agree? | A plan includes 8,000 queries, the source says 5,000. | The highlighted number and the original passage |
| Does the citation point to the right place? | The license is documented, but in a different source. | The cited passage alongside a suggested replacement |
| Is anything missing? | A claim about telephone support has no matching evidence. | Other retrieved passages before deciding |
| Do the sources disagree? | Two documents give different closing times. | Both documents and which one still applies |

A check only describes the supplied material. A supported claim can still be wrong if the sources are wrong. The model can also miss paraphrases and negations. Treat every report as a review aid.

<details>
<summary>See a citation correction with the underlying model scores</summary>

<img src="docs/images/citation-en.png" alt="A license citation pointing at a pricing page, with the actual license passage above it" width="680">

</details>

## Use it in a pipeline

```python
from claimpier import Auditor

auditor = Auditor()  # Load the model once.
report = auditor.audit({
    "answer": "Maps can be exported [2].",
    "sources": [
        {"id": "1", "title": "Manual", "text": "Maps can be exported."},
        {"id": "2", "title": "Pricing", "text": "The trial lasts 30 days."},
    ],
})
claim = report["claims"][0]
print(claim["verdict"], claim["attribution"], claim["suggestion"])
# supported misattributed 1
```

```sh
claimpier audit examples/tidedb.en.json --format markdown
claimpier batch examples/batch.jsonl --strict > reports.jsonl
```

With `--strict` the CLI exits with `1` when any sentence needs review. The supplied examples intentionally trigger this. Invalid input or a missing model returns `2`. [JSON contract and HTTP examples](docs/API.md)

## Design and evaluation

- A small BM25 index ranks passages across all sources and adds a candidate for every known citation.
- A pinned [multilingual mDeBERTa model](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli) compares each premise and hypothesis through ONNX Runtime. Numeric and wording checks can override a score.
- Reports preserve source IDs, exact excerpts, character offsets, model scores and the rule behind each decision. You can swap in a custom scorer through the [Python API](docs/API.md).
- The browser reads JSON, TXT and Markdown files. It never fetches a document URL. Input history stays out of local storage and server logs. Exported reports contain source text.

In the [diagnostic suite](docs/EVALUATION.md), the default configuration matched 55 of 72 sentence-pair labels. It matched both evidence and attribution on 22 of 25 claims in eight multi-document examples and 22 of 24 claims in six Traditional Chinese examples. We used these small, author-written sets during development. Evaluate on your own data before using the results as a gate.

## Development

```sh
python -m unittest discover -s tests -v
npm ci --ignore-scripts
npx playwright install chromium --only-shell
npm test
```

Node.js 22+ is used only for browser tests and screenshots. To run the model-dependent tests, fetch the weights and set `CLAIMPIER_TEST_MODEL=deberta`. See [CONTRIBUTING.md](CONTRIBUTING.md) for details.

Released under [MIT](LICENSE). [Third-party notices](THIRD_PARTY.md) · [Release notes](CHANGELOG.md)
