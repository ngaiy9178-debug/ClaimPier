# Contributing

Bug reports, tests, language improvements and alternative local scorers are welcome. Small reproducible examples are particularly useful.

## Start a checkout

Use Python 3.10+ in a virtual environment. Node.js 22+ is needed only for the browser suite and screenshots.

```sh
python -m pip install -e .
python -m pip install "ruff==0.17.8" build
python -m claimpier serve --model rules --open
```

To use the default model, run `python -m claimpier fetch` and restart the service without `--model rules`. Set `CLAIMPIER_HOME` to place the cache outside your home directory. Never commit model weights, credentials or real customer documents.

| Area | Files |
| --- | --- |
| Sentence and citation boundaries | [text.py](claimpier/text.py) |
| Evidence retrieval | [retrieval.py](claimpier/retrieval.py) |
| Model adapter and file verification | [model.py](claimpier/model.py) |
| Verdicts, attribution and suggestions | [audit.py](claimpier/audit.py) |
| API and CLI | [server.py](claimpier/server.py), [cli.py](claimpier/cli.py) |
| Local workbench | [claimpier/web](claimpier/web) |
| Diagnostic data | [benchmarks](benchmarks) |

The browser interface uses standard ES modules without a build step. Keep new text in `i18n.js` and provide Simplified Chinese, English and Traditional Chinese strings. Use text nodes or escape untrusted values with `esc`. Preserve Unicode offsets in both Python and JavaScript.

## Check a change

```sh
ruff check claimpier benchmarks tests tools
ruff format --check claimpier benchmarks tests tools
python -m unittest discover -s tests -v
npm ci --ignore-scripts
npx playwright install chromium --only-shell
npm test
```

Default tests use a deterministic rules baseline and test doubles. The real-model Python test is skipped unless `CLAIMPIER_TEST_MODEL` is set. For the complete suite after fetching the model, use `export CLAIMPIER_TEST_MODEL=deberta` in a POSIX shell or `$env:CLAIMPIER_TEST_MODEL = 'deberta'` in PowerShell. Then rerun the Python and browser suites. On Linux, Playwright may also require system libraries.

Run `npm run screenshots` with the default model to regenerate the six workbench images. Run `node tools/social.mjs` to regenerate the [social preview](docs/images/social-preview.png). Use `npx prettier --check "claimpier/web/*.{js,css,html}" "tools/*.mjs" "tests/browser/*.js" playwright.config.js` to check formatting.

## Submit a change

- Include a small, invented example and the expected label for a scoring or parsing bug.
- Show both an improvement and a remaining failure when changing model policy. Follow [the evaluation guide](docs/EVALUATION.md) to compare results. Explain any fixture edits.
- If a source ID, verdict or output field changes, update [the API reference](docs/API.md) and compatibility tests together.
- Keep examples free of personal data. A report can reproduce private source excerpts.
- For private security concerns use the repository's private reporting option if enabled. Do not publish secrets or sensitive logs in issues.

Changes are contributed under the [MIT license](LICENSE). See [release preparation](docs/RELEASING.md) for packaging.
