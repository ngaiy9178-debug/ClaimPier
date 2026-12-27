# ClaimPier 1.0.0 · Local AI citation checks

A model can give the right answer and still cite the wrong source. ClaimPier checks each sentence against the documents you supply, shows the original evidence and checks the citation separately.

**Try the included example.** The answer promises 8,000 monthly queries. The manual says 5,000. A second claim gives the right license but cites the pricing page. Inspect the two passages, try the suggested citation and undo the edit.

- Run multilingual mDeBERTa inference locally on a CPU, without an API key.
- Review individual claims in English, Traditional Chinese or Simplified Chinese.
- Export JSON and Markdown, process JSONL batches or use Python, HTTP and the CLI.

## Choose a download

| File | Use |
| --- | --- |
| `ClaimPier-1.0.0-windows-x64.zip` | Extract the entire ZIP and double-click `Start-ClaimPier.cmd`. Includes Python and the model. Unsigned. |
| `ClaimPier-1.0.0-source.zip` | Full project snapshot with examples, test fixtures and docs. |
| `claimpier-1.0.0-py3-none-any.whl` | Install with pip in a Python 3.10+ environment. |
| `claimpier-1.0.0.tar.gz` | Python source distribution. |
| `SHA256SUMS.txt` | Checksums for the four files above. |

For a Python installation run `claimpier fetch` once (about 355 MB), then `claimpier serve --open`. The Windows package already includes both model files.

## Limits

This tool checks consistency with supplied documents. The documents may themselves be wrong. On small author-written diagnostics used during development, the default configuration matched 55 of 72 sentence-pair labels. It matched both labels on 22 of 25 claims in multi-source examples and 22 of 24 claims in the separate Traditional Chinese set. It misses some paraphrases and contradictions. Inspect important cases manually.

## 繁體中文

ClaimPier 能逐句查核 AI 回答，對照原文並找出錯引的資料。Windows x64 版已包含模型，完整解壓縮後按兩下 `Start-ClaimPier.cmd` 即可在本機使用。先看範例中第 2 句的數字差異，再試著修正第 3 句的引用編號。模型可能漏判，重要內容仍需人工核對。
