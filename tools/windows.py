"""Build a self-contained Windows x64 ZIP without touching a system installation.

Run from a source checkout with: python -m tools.windows
All runtime archives and both model files are verified before they are used.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from claimpier import __version__
from claimpier.model import DEFAULT_MODEL, MODELS, download, model_dir, verify

ROOT = Path(__file__).resolve().parents[1]
TITLE = f"ClaimPier-{__version__}-windows-x64"
PYTHON = "python-3.13.15-embed-amd64.zip"
PYPI = "https://files.pythonhosted.org/packages/"
FILES = {
    PYTHON: (
        "https://www.python.org/ftp/python/3.13.15/" + PYTHON,
        "d1f04d990aee1253d8569e8e5104e30fa9f5fa830899f14843448872d936a2cf",
    ),
    "numpy-2.4.3-cp313-cp313-win_amd64.whl": (
        PYPI + "b1/3c/88af0040119209b9b5cb59485fa48b76f372c73068dbf9254784b975ac53/"
        "numpy-2.4.3-cp313-cp313-win_amd64.whl",
        "0a60e17a14d640f49146cb38e3f105f571318db7826d9b6fef7e4dce758faecd",
    ),
    "onnxruntime-1.24.4-cp313-cp313-win_amd64.whl": (
        PYPI + "05/fb/a592736d968c2f58e12de4d52088dda8e0e724b26ad5c0487263adb45875/"
        "onnxruntime-1.24.4-cp313-cp313-win_amd64.whl",
        "3b6ba8b0181a3aa88edab00eb01424ffc06f42e71095a91186c2249415fcff93",
    ),
    "tokenizers-0.22.2-cp39-abi3-win_amd64.whl": (
        PYPI + "65/71/0670843133a43d43070abeb1949abfdef12a86d490bea9cd9e18e37c5ff7/"
        "tokenizers-0.22.2-cp39-abi3-win_amd64.whl",
        "c9ea31edff2968b44a88f97d784c2f16dc0729b8b143ed004699ebca91f05c48",
    ),
    "tokenizers-LICENSE.txt": (
        "https://raw.githubusercontent.com/huggingface/tokenizers/v0.22.2/LICENSE",
        "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4",
    ),
}

LAUNCH = r"""@echo off
setlocal
set "CLAIMPIER_HOME=%~dp0models"
echo ClaimPier - loading the local AI model...
echo Keep this window open. Press Ctrl+C to stop.
"%~dp0runtime\python.exe" -B -X utf8 -m claimpier serve --port 0 --open
if errorlevel 1 pause
"""
COMMAND = r"""@echo off
setlocal
set "CLAIMPIER_HOME=%~dp0models"
"%~dp0runtime\python.exe" -B -X utf8 -m claimpier %*
exit /b %errorlevel%
"""


def runtime_archive(cache: Path, name: str) -> Path:
    path = cache / name
    url, expected = FILES[name]
    if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == expected:
        return path
    print(f"Downloading {name}", flush=True)
    with urllib.request.urlopen(url, timeout=90) as response:
        content = response.read()
    if hashlib.sha256(content).hexdigest() != expected:
        raise ValueError(f"Invalid archive: {name}")
    path.write_bytes(content)
    return path


def assemble(folder: Path, cache: Path) -> None:
    runtime = folder / "runtime"
    packages = runtime / "packages"
    for name in FILES:
        path = runtime_archive(cache, name)
        if name.endswith(".txt"):
            shutil.copyfile(path, folder / name)
            continue
        with zipfile.ZipFile(path) as archive:
            archive.extractall(runtime if name == PYTHON else packages)
    # Keep Python isolated from the host's packages and PYTHONPATH.
    (runtime / "python313._pth").write_text("python313.zip\n.\npackages\n", encoding="ascii")
    app = packages / "claimpier"
    (app / "web").mkdir(parents=True)
    for pattern in (
        "*.py",
        "web/*.py",
        "web/*.css",
        "web/*.js",
        "web/*.html",
        "web/*.json",
        "web/*.svg",
    ):
        for path in (ROOT / "claimpier").glob(pattern):
            shutil.copyfile(path, app / path.relative_to(ROOT / "claimpier"))

    key = DEFAULT_MODEL
    if not verify(key):
        download(key)
    dest = folder / "models" / key
    dest.mkdir(parents=True)
    for name in MODELS[key].files():
        leaf = Path(name).name
        shutil.copyfile(model_dir(key) / leaf, dest / leaf)

    (folder / "examples").mkdir()
    for path in (ROOT / "examples").glob("*.json*"):
        shutil.copyfile(path, folder / "examples" / path.name)
    for doc in ("LICENSE", "THIRD_PARTY.md", "docs/WINDOWS.md"):
        shutil.copyfile(ROOT / doc, folder / Path(doc).name)
    for name, body in [("Start-ClaimPier.cmd", LAUNCH), ("claimpier.cmd", COMMAND)]:
        (folder / name).write_text(body, encoding="ascii", newline="\r\n")


def build(output: Path, cache: Path) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    cache.mkdir(parents=True, exist_ok=True)
    final = output / (TITLE + ".zip")
    with tempfile.TemporaryDirectory(dir=output) as temp:
        folder = Path(temp) / TITLE
        folder.mkdir()
        assemble(folder, cache)
        temp_zip = Path(temp) / "package.zip"
        with zipfile.ZipFile(temp_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=4) as archive:
            for path in sorted(folder.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(temp))
        os.replace(temp_zip, final)
    return final


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--cache", type=Path, default=ROOT / "tmp" / "windows")
    args = parser.parse_args()
    print(build(args.output, args.cache))
