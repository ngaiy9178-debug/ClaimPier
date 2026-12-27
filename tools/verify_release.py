"""Check a local release against HEAD, without installing it or accessing the network."""

from __future__ import annotations

import argparse
import hashlib
import tarfile
import zipfile
from pathlib import Path

from claimpier import __version__
from claimpier.model import DEFAULT_MODEL, MODELS

from .release import ROOT, git, sha256
from .windows import TITLE


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def check_windows(path: Path, package: dict[str, bytes]) -> None:
    prefix = TITLE + "/"
    with zipfile.ZipFile(path) as archive:
        for name in (
            "Start-ClaimPier.cmd",
            "claimpier.cmd",
            "runtime/python.exe",
            "runtime/LICENSE.txt",
            "runtime/packages/onnxruntime/LICENSE",
            "runtime/packages/onnxruntime/ThirdPartyNotices.txt",
            "tokenizers-LICENSE.txt",
            "LICENSE",
            "WINDOWS.md",
            "THIRD_PARTY.md",
            "examples/tidedb.zh-TW.json",
        ):
            require(archive.getinfo(prefix + name).file_size > 0, f"Missing {name}")
        for name, data in package.items():
            found = archive.read(prefix + "runtime/packages/" + name)
            require(found == data, f"Windows package differs from source at {name}")
        for filename, digest in MODELS[DEFAULT_MODEL].files().items():
            key = prefix + f"models/{DEFAULT_MODEL}/{Path(filename).name}"
            actual = hashlib.sha256()
            with archive.open(key) as stream:
                for block in iter(lambda: stream.read(1024 * 1024), b""):
                    actual.update(block)
            require(actual.hexdigest() == digest, f"Wrong model file {key}")
        require(archive.testzip() is None, "Damaged Windows runtime ZIP")


def verify(folder: Path, with_windows: bool) -> None:
    project = f"ClaimPier-{__version__}"
    wheel = f"claimpier-{__version__}-py3-none-any.whl"
    source = project + "-source.zip"
    sdist = f"claimpier-{__version__}.tar.gz"
    windows = TITLE + ".zip"
    assets = [source, sdist, wheel]
    if with_windows:
        assets.append(windows)
    expected = sorted(f"{sha256(folder / name)}  {name}" for name in assets)
    stored = (folder / "SHA256SUMS.txt").read_text(encoding="ascii").splitlines()
    require(sorted(stored) == expected, "Checksums or artifact names do not match")

    tracked = set(git("ls-tree", "-r", "--name-only", "HEAD").splitlines())
    with zipfile.ZipFile(folder / source) as archive:
        require(
            archive.comment.decode("ascii") == git("rev-parse", "HEAD"), "Wrong source revision"
        )
        prefix = project + "/"
        names = {item.filename for item in archive.infolist() if not item.is_dir()}
        require(names == {prefix + name for name in tracked}, "Unexpected source files")
        require(archive.testzip() is None, "Damaged source ZIP")
        package = {
            name: archive.read(prefix + name) for name in tracked if name.startswith("claimpier/")
        }

    with zipfile.ZipFile(folder / wheel) as archive:
        require(archive.testzip() is None, "Damaged wheel")
        names = set(archive.namelist())
        files = {name for name in names if name.startswith("claimpier/")}
        require(files == set(package), "Unexpected package contents in wheel")
        for doc in ("LICENSE", "THIRD_PARTY.md"):
            key = f"claimpier-{__version__}.dist-info/licenses/{doc}"
            require(key in names, f"Missing {doc} in wheel")
        for name, data in package.items():
            require(archive.read(name) == data, f"Wheel differs from source at {name}")

    with tarfile.open(folder / sdist) as archive:
        names = set(archive.getnames())
        for name, data in package.items():
            stream = archive.extractfile(f"claimpier-{__version__}/{name}")
            require(stream is not None and stream.read() == data, f"sdist differs at {name}")
    for name in names | tracked:
        require(not name.endswith((".onnx", ".pyc", ".whl", ".part")), f"Unexpected file {name}")

    if with_windows:
        check_windows(folder / windows, package)
    print(f"Verified {len(assets)} archives, {len(package)} package files and SHA256SUMS.txt.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--skip-windows", action="store_true")
    args = parser.parse_args()
    verify(args.output, not args.skip_windows)
