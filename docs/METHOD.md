# How ClaimPier decides

ClaimPier evaluates consistency with **the supplied source text**. It does not search the web, determine which document is authoritative or infer which source is newer.

## 1. Parse the answer

[The parser](../claimpier/text.py) separates English and Chinese sentences using punctuation, line breaks and semicolons, with exceptions for some abbreviations and decimals. It removes simple list prefixes and citation markers from model input. The original answer and reference positions stay available as Unicode offsets.

One sentence can make several claims. For best results, write one checkable statement per sentence. Question answering, pronoun resolution, arbitrary Markdown and multi-hop inference are outside this parser's scope.

## 2. Retrieve candidate evidence

[The index](../claimpier/retrieval.py) splits sources into passages. A long unpunctuated line becomes overlapping windows of at most 480 characters with 64 characters of overlap. Each quotation is a slice of the original text.

The index normalizes case and width, extracts words and numbers, and includes individual CJK characters and adjacent character pairs. A small English stop list suppresses common words. Ranking uses BM25 with `k1 = 1.2` and `b = 0.75`. Ties follow input order.

We take the global top five by default and add the best available passage of every cited source absent from that list. Searching globally makes it possible to detect when another source supports a miscited statement. A low-ranking passage can still be missed. Try a higher `--top-k` or shorter, more focused source documents when that happens.

## 3. Compare each passage with the claim

The [local scorer](../claimpier/model.py) passes the *source* as the premise and the *claim* as the hypothesis to an NLI classifier. The model returns entailment, neutral and contradiction logits. We apply softmax and retain all three scores. Scores are model outputs for a pair of strings. They do not measure the chance that an assertion is true in the world.

| CLI option | Approximate download | Use |
| --- | ---: | --- |
| `deberta` | 355 MB | Default [mDeBERTa v3 MNLI/XNLI](https://huggingface.co/MoritzLaurer/mDeBERTa-v3-base-mnli-xnli) |
| `minilm` | 231 MB | Experimental [MiniLM v2 FP16](https://huggingface.co/onnx-community/multilingual-MiniLMv2-L6-mnli-xnli-ONNX). More false contradictions on the diagnostic examples. |
| `rules` | 0 | Text matching, numeric and schedule checks. No model. |

Each model is pinned to an immutable revision and local files are verified with SHA-256 before loading. Fetch explicitly with `claimpier fetch --model minilm` or `claimpier fetch`. Files live under `~/.cache/claimpier/<model>/` unless `CLAIMPIER_HOME` is set. To provision an offline host, copy the selected model directory and run `claimpier verify --model deberta` on that host.

Both models run on CPU. mDeBERTa uses quantized ONNX weights. MiniLM uses an FP16 graph with basic runtime optimizations to avoid a layer normalization fusion error on some CPUs. The runtime sends pairs individually to keep unrelated examples from affecting dynamic quantization scales. Pairs longer than 512 tokens receive no neural score. The model never silently truncates the text.

### Decision order

[Decision logic](../claimpier/audit.py) is deliberately conservative. Rules and thresholds apply to each candidate independently.

1. Normalized matching text yields `supported / exact`. This can override an uncertain score.
2. A different explicit interval in an otherwise identical once-per-period statement can yield `contradicted / frequency_change`. A single changed number in a matching template can yield `contradicted / numeric_change`. Qualifiers, numbered subjects, percentages and multiple numeric slots limit these checks. They do not perform unit conversion, arithmetic or general date reasoning.
3. With no score, remaining pairs are `insufficient`. The reason distinguishes `rules_only` and `too_long`.
4. Contradiction requires score ≥ 0.78 and at least 40% query-term overlap. For scores ≥ 0.95 the overlap floor is 20%.
5. Entailment requires score ≥ 0.80 and at least 15% overlap, or score ≥ 0.95. A new numeric value or a change confined to selected key terms such as directions or weekdays blocks acceptance. The `changed_operation` check also abstains when the two passages refer to disjoint recognized document operations, such as editing and exporting. These checks cover a limited vocabulary in English and Chinese.
6. All other pairs remain `insufficient`. In particular, missing evidence is different from evidence of a contradiction.

Overlap is the fraction of unique query terms also found in the passage. These thresholds are review policies, not calibrated probabilities. Numeric checks may flag different entities with a similar description. Low lexical overlap can hide translations and paraphrases.

## 4. Combine evidence and assign citations

| Supporting passage found | Contradicting passage found | Verdict |
| --- | --- | --- |
| Yes | No | `supported` |
| No | Yes | `contradicted` |
| Yes | Yes | `disputed` |
| No | No | `insufficient` |

The citation label is selected separately, in the order below.

| Condition | Attribution |
| --- | --- |
| No citation markers | `uncited` |
| At least one referenced ID does not exist | `unknown` |
| Claim verdict is anything other than supported | `unverified` |
| Every referenced source contains supporting evidence | `verified` |
| Only some referenced sources support the claim | `partial` |
| Supporting evidence is found only outside the cited set | `misattributed` |

A replacement is suggested only for a supported, undisputed claim with exactly one supporting source, at most one marker and at most one unique cited ID. Applying a suggestion changes just the marker, then runs a fresh audit. It never changes the factual text. Inspect the passage before applying a suggestion.

The ring in the UI shows `supported / total`, including supported claims with wrong or missing citations. The **Needs review** filter instead shows every claim that lacks a verified citation.
