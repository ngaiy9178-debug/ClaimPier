# Preparing a release

Work in a clean Git checkout. All commands here build or check **local files**. Publishing is a separate decision.

## Before building

1. Keep the version in `claimpier/__init__.py`, `pyproject.toml` and the two npm metadata files in sync. Update the [changelog](../CHANGELOG.md) and review [third-party notices](../THIRD_PARTY.md).
2. Run the [unit, browser and real-model checks](../CONTRIBUTING.md). Compare both [diagnostics](EVALUATION.md) to the previous release. Regenerate screenshots if the interface has changed.
3. Commit the release files. Check `git status --porcelain` is empty. If the matching version tag exists it must already point to the commit being built.

## Build and verify

Use a dedicated Python 3.10+ virtual environment. From the repository root run the following commands.

```sh
python -m pip install build twine
python -m tools.release --output dist
python -m tools.verify_release --output dist
python -m twine check --strict dist/*.whl dist/*.tar.gz
```

Use a new output directory for each release. The default build includes a Windows x64 application, a Git source ZIP, a Python source distribution and wheel, and `SHA256SUMS.txt`. To build only the source and Python archives, pass `--skip-windows` to both `tools.release` and `tools.verify_release`.

The first portable build retrieves the pinned [runtime archives](../tools/windows.py) and the [default model](../claimpier/model.py). Use `--cache PATH` for the runtime archives and `CLAIMPIER_HOME` for the model store. With populated caches and the build requirements already installed, `--no-isolation` skips build environment provisioning. The verification command reads the archives locally, checks the source commit, compares package files across archives and validates the included model digests. Archive timestamps may change between builds.

## Test the artifacts

- Install the wheel in a fresh environment. From **outside** the checkout, run `claimpier --version`, `claimpier verify` and `claimpier audit path/to/examples/tidedb.en.json --strict` after provisioning the model. The sample should return 1 for review.
- On Windows, extract the full ZIP and follow the [Windows guide](WINDOWS.md). Check the bundled model and launch the UI. Confirm that applying the license suggestion changes only the reference, then undo it. The standalone package is unsigned.
- For a browser suite against the extracted package, set `CLAIMPIER_PYTHON` to its absolute `runtime\python.exe` path, `CLAIMPIER_HOME` to its `models` directory and `CLAIMPIER_TEST_MODEL` to `deberta`. Run `npm test` in the checkout.
- Verify the source ZIP opens without the runtime, model cache, dependencies, credentials or personal data. Check that the README images are visible.

Once the artifacts pass review, create an annotated tag matching the version. Publish that tag and the verified files together if authorized. Keep the runtime and the model weights out of the Git tree. The [social preview](images/social-preview.png) can be used in repository settings.
