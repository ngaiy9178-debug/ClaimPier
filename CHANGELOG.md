# Changelog

## 1.0.0 — 2026-12-27

First public-ready release.

- Audit each answer sentence against the supplied passages and check citation attribution separately.
- Inspect contradictory sources, numeric changes, exact source offsets and local model scores.
- Review one suggested citation change at a time, recheck the answer and undo the change.
- Work in English, Simplified Chinese or Traditional Chinese. Import JSON, TXT and Markdown. Export JSON, Markdown and JSONL.
- Integrate with a Python API, loopback HTTP endpoint or CLI with a strict review exit code.
- Run pinned mDeBERTa or MiniLM models on CPU, or use the explicitly labeled rules baseline.
- Reproduce [diagnostics](docs/EVALUATION.md) and build the self-contained Windows x64 release locally.

Known limitations include single-sentence evidence, imperfect handling of negation and numbers, and retrieval failures when passages share few terms with a claim.
