"""Pinned local NLI backends. Only the explicit download command uses the network."""

from __future__ import annotations

import hashlib
import math
import os
import tempfile
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Spec:
    name: str
    repo: str
    revision: str
    weights: str
    tokenizer: str
    filename: str = "model_quantized.onnx"

    def files(self) -> dict[str, str]:
        return {"tokenizer.json": self.tokenizer, f"onnx/{self.filename}": self.weights}


MODELS = {
    "deberta": Spec(
        "mDeBERTa v3",
        "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli",
        "8adb042d524ecd5c26d3e3ba0e3fbcf7e2d0864c",
        "27c39e884c14b03cf46cfc5485971b6db70ff330220d93dfe729c63fde43af0e",
        "3aca3ce69a0a35aeb144a52c4f1d41c4246b8785f8f398315cc8fb6b24057810",
    ),
    "minilm": Spec(
        "MiniLM v2 FP16",
        "onnx-community/multilingual-MiniLMv2-L6-mnli-xnli-ONNX",
        "ca5daf3d11b6c4b3143b1f4602a2edfb64c3ad7e",
        "911561370b93632d5c6f5c1541454382ebc263ee7915e695a8565fcc8830175e",
        "d0091a328b3441d754e481db5a390d7f3b8dabc6016869fd13ba350d23ddc4cd",
        filename="model_fp16.onnx",
    ),
}
DEFAULT_MODEL = "deberta"
BACKENDS = (*MODELS, "rules")


class ModelError(RuntimeError):
    """Model missing, damaged, or not usable on this host."""


@dataclass(frozen=True)
class Scores:
    entailment: float
    neutral: float
    contradiction: float


class Scorer(Protocol):
    name: str
    revision: str

    def predict(self, premise: str, hypothesis: str) -> Scores | None:
        """Return three NLI scores, or None if the full pair cannot be evaluated."""
        ...


def model_dir(key: str) -> Path:
    root = os.environ.get("CLAIMPIER_HOME") or Path.home() / ".cache" / "claimpier"
    return Path(root).expanduser() / key


def _matches(path: Path, digest: str) -> bool:
    if not path.is_file():
        return False
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
    return checksum.hexdigest() == digest


def verify(key: str) -> bool:
    return all(
        _matches(model_dir(key) / Path(name).name, expected)
        for name, expected in MODELS[key].files().items()
    )


def download(key: str, progress: Callable[[str], None] = print) -> None:
    """Stream to a sibling file. Never replace working weights with a partial download."""
    spec = MODELS[key]
    root = model_dir(key)
    root.mkdir(parents=True, exist_ok=True)
    for name, expected in spec.files().items():
        path = root / Path(name).name
        if _matches(path, expected):
            progress(f"Verified {path.name}")
            continue
        url = f"https://huggingface.co/{spec.repo}/resolve/{spec.revision}/{name}"
        progress(f"Downloading {url}")
        temp_path = None
        try:
            checksum = hashlib.sha256()
            with tempfile.NamedTemporaryFile(dir=root, suffix=".part", delete=False) as temp:
                temp_path = Path(temp.name)
                with urllib.request.urlopen(url, timeout=90) as response:
                    for block in iter(lambda: response.read(1024 * 1024), b""):
                        checksum.update(block)
                        temp.write(block)
            if checksum.hexdigest() != expected:
                raise ModelError(f"SHA-256 mismatch for {name}. Download discarded.")
            os.replace(temp_path, path)
        finally:
            if temp_path is not None:
                temp_path.unlink(missing_ok=True)
    progress(f"{spec.name} is ready in {root}")


class LocalNLI:
    """Run unpadded pairs separately. Dynamic int8 scales then ignore unrelated cases."""

    def __init__(self, key: str = DEFAULT_MODEL, threads: int = 4) -> None:
        if key not in MODELS:
            raise ValueError(f"Unknown model: {key}")
        if not verify(key):
            raise ModelError(
                f"Missing or invalid {key} model. Run: python -m claimpier fetch --model {key}"
            )
        try:
            import numpy
            import onnxruntime
            from tokenizers import Tokenizer
        except (ImportError, OSError) as exc:
            raise ModelError(
                "Could not load the inference libraries. For a checkout, run "
                "'python -m pip install .'. For Windows, check WINDOWS.md for DLL requirements."
            ) from exc
        self.name = MODELS[key].name
        self.revision = MODELS[key].revision
        self._np = numpy
        try:
            self._tokenizer = Tokenizer.from_file(str(model_dir(key) / "tokenizer.json"))
            self._tokenizer.no_padding()
            self._tokenizer.no_truncation()
            options = onnxruntime.SessionOptions()
            options.intra_op_num_threads = max(1, min(threads, os.cpu_count() or 1))
            options.inter_op_num_threads = 1
            options.add_session_config_entry("session.intra_op.allow_spinning", "0")
            if key == "minilm":
                # Extended FP16 LayerNorm fusion fails on some CPU runtimes.
                options.graph_optimization_level = (
                    onnxruntime.GraphOptimizationLevel.ORT_ENABLE_BASIC
                )
            self._session = onnxruntime.InferenceSession(
                str(model_dir(key) / MODELS[key].filename),
                sess_options=options,
                providers=["CPUExecutionProvider"],
            )
        except Exception as exc:
            raise ModelError(f"Failed to initialize {self.name} on this CPU.") from exc

    def predict(self, premise: str, hypothesis: str) -> Scores | None:
        try:
            return self._predict(premise, hypothesis)
        except ModelError:
            raise
        except Exception as exc:
            # Native libraries raise different errors. Avoid sending input text to logs.
            raise ModelError("The local model could not score this pair.") from exc

    def _predict(self, premise: str, hypothesis: str) -> Scores | None:
        encoded = self._tokenizer.encode(premise, hypothesis)
        if len(encoded.ids) > 512:
            # Cutting a negation or a number off the end can reverse the meaning.
            return None
        np = self._np
        inputs = {
            "input_ids": np.array([encoded.ids], dtype=np.int64),
            "attention_mask": np.array([encoded.attention_mask], dtype=np.int64),
        }
        logits = [float(v) for v in self._session.run(None, inputs)[0][0]]
        # Both pinned config.json files use entailment, neutral, contradiction.
        if len(logits) != 3 or not all(map(math.isfinite, logits)):
            raise ModelError("Unexpected NLI output")
        shifted = [math.exp(x - max(logits)) for x in logits]
        return Scores(*(x / sum(shifted) for x in shifted))


def load_scorer(key: str) -> Scorer | None:
    return None if key == "rules" else LocalNLI(key)
