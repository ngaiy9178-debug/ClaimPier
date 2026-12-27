# Diagnostic results for v1.0.0

**What this measures.** These small fixtures were written for this project. English and Simplified Chinese sentence pairs often translate the same scenario, so they are correlated. A separate set exercises Traditional Chinese. There are no independent annotations or production data. Use the fixtures to reproduce decisions and catch regressions.

## Sentence pairs

[The check set](../benchmarks/check.jsonl) has 72 pairs, 36 per language and 24 per expected label. Each case supplies one passage and one claim so retrieval does not hide a model error. Macro-F1 averages the F1 scores of support, contradiction and insufficient evidence.

| Configuration | Correct | Macro-F1 | Chinese | English |
| --- | ---: | ---: | ---: | ---: |
| [mDeBERTa v3](../benchmarks/results/check-deberta.json) | 55/72 | 0.768 | 31/36 | 24/36 |
| [MiniLM v2 FP16](../benchmarks/results/check-minilm.json) | 49/72 | 0.688 | 25/36 | 24/36 |
| [Rules](../benchmarks/results/check-rules.json) | 32/72 | 0.372 | 16/36 | 16/36 |

The optional MiniLM model flagged 19 of 24 contradictions. It also labeled 11 of 24 insufficient cases as contradictions, so verify those warnings against the text. We selected the [FP16 file](https://huggingface.co/onnx-community/multilingual-MiniLMv2-L6-mnli-xnli-ONNX/tree/ca5daf3d11b6c4b3143b1f4602a2edfb64c3ad7e/onnx) after comparing three variants. On the 48 development pairs FP16 matched 33 labels, INT8 matched 23 and UINT8 matched 22. The corresponding results on this regression set were 49, 32 and 33. The default remains mDeBERTa.

### Default configuration confusion matrix

Rows are expected labels. Columns are predictions.

| Expected | Supported | Contradicted | Insufficient |
| --- | ---: | ---: | ---: |
| Supported | 17 | 0 | 7 |
| Contradicted | 0 | 14 | 10 |
| Insufficient | 0 | 0 | 24 |

The model and policy missed seven valid paraphrases and ten contradictions. For instance, `en-04` rephrases a deposit exemption, and `en-23` changes Tuesday to Wednesday. Both were sent for review. Do not read the absence of false supports in this final run as a guarantee.

**Development history.** A separate [48-pair development set](../benchmarks/dev.jsonl) informed model choice and the overlap thresholds. The initial 72-pair run scored 55/72, including a false support on `zh-18` (“樓上” versus “樓下” in Traditional Chinese). A narrowly scoped key-term check now routes this example to `insufficient`. It is still an error relative to the expected contradiction. After that adjustment only this row changed, leaving 55/72 correct. The check set therefore serves as a regression set.

## Full answer and source audits

[Eight fictional cases](../benchmarks/rag.jsonl) exercise sentence boundaries, references, multiple sources and missing evidence. The annotated set contains 25 claims, including 21 with a designated evidence source. A joint match requires both the evidence verdict and citation label to agree with the annotation.

| Configuration | Verdict | Citation | Both |
| --- | ---: | ---: | ---: |
| [mDeBERTa v3](../benchmarks/results/rag-deberta.json) | 22/25 | 24/25 | 22/25 |
| [MiniLM v2 FP16](../benchmarks/results/rag-minilm.json) | 22/25 | 22/25 | 21/25 |
| [Rules](../benchmarks/results/rag-rules.json) | 18/25 | 22/25 | 18/25 |

With `top_k=5`, candidates included the designated source in 21/21 applicable cases. Each case has just three short documents. This does not establish retrieval quality on large corpora.

| Case and claim | Expected | Returned | Review note |
| --- | --- | --- | --- |
| `course-en` 1 | Supported, verified | Insufficient, unverified | “Members do not pay” implies free lessons. |
| `bike-en` 3 | Contradicted, unverified | Insufficient, unverified | Service during daylight hours only excludes overnight service. |
| `release-en` 2 | Contradicted, unverified | Insufficient, unverified | Requiring a network connection conflicts with entirely offline use. |

## Traditional Chinese cases

The [six additional cases](../benchmarks/rag.zh-TW.jsonl) contain 24 claims. A false verification means that the system assigned `verified` to a claim with a different expected citation label.

| Configuration | Verdict | Citation | Both | False verifications |
| --- | ---: | ---: | ---: | ---: |
| [mDeBERTa v3](../benchmarks/results/rag-zh-TW-deberta.json) | 22/24 | 23/24 | 22/24 | 0 |
| [MiniLM v2 FP16](../benchmarks/results/rag-zh-TW-minilm.json) | 22/24 | 23/24 | 22/24 | 0 |
| [Rules](../benchmarks/results/rag-zh-TW-rules.json) | 20/24 | 22/24 | 20/24 | 0 |

The initial default run matched both labels on 19/24 claims and falsely verified two. We used those errors to improve the policy. Exporting a transcript did not establish editing permission. A monthly update conflicted with a quarterly update. The numeric rule also mistook `預約` (reserve) for `約` (approximately). The original English and Simplified Chinese results remained unchanged. These are regression results after tuning.

The default model still missed the offline speech recognition paraphrase in `voice-notes` and the conflict between members-only access and non-member use in `makerspace`. Both remained unverified.

## Reproduce

From a checkout with dependencies installed, run the following. `fetch` requires internet access only for missing or invalid files. The evaluation runs locally.

```sh
python -m claimpier fetch
python -m benchmarks.evaluate --model deberta --output pairs.json
python -m benchmarks.rag --model deberta --output rag.json
python -m benchmarks.rag --input benchmarks/rag.zh-TW.jsonl --model deberta
python -m benchmarks.evaluate --split dev
python -m benchmarks.evaluate --model rules
python -m claimpier fetch --model minilm
python -m benchmarks.evaluate --model minilm
python -m benchmarks.rag --model minilm
```

The stored reports used Python 3.11 on Windows x64, ONNX Runtime 1.24.4, Tokenizers 0.22.2 and NumPy 2.4.3. [Model revisions and digests](../claimpier/model.py) are pinned. Floating-point values can vary across machines and library versions.

## Test your own labeled answers

Collect representative questions, freeze your answers and sources, and label them independently. Save a UTF-8 JSONL file using the [case format](API.md). Add a unique case `id` and an `expected` array with one object per parsed sentence in order. Each object specifies a verdict, an attribution and a designated source ID, or `null` if no evidence is expected. For example, this line tests a correct statement with a wrong citation.

```json
{"id":"maps","answer":"Maps can be exported [2].","sources":[{"id":"1","text":"Maps can be exported."},{"id":"2","text":"Trial terms."}],"expected":[{"verdict":"supported","attribution":"misattributed","evidence":"1"}]}
```

Run `python -m benchmarks.rag --input cases.jsonl --output results.json`. Inspect individual rows. Track false verification and missed contradictions separately. Re-run on the same fixtures whenever the retrieval or model settings change.
