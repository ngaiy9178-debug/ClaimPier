"""Build local release files from a clean checkout. This command never publishes."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from claimpier import __version__

from . import windows

ROOT = Path(__file__).resolve().parents[1]


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build(output: Path, cache: Path, with_windows: bool, isolated: bool) -> list[Path]:
    if git("status", "--porcelain"):
        raise SystemExit("Commit your changes before building a release.")
    tag = f"v{__version__}"
    if git("tag", "--list", tag) and git("rev-list", "-n", "1", tag) != git("rev-parse", "HEAD"):
        raise SystemExit(f"The existing {tag} tag points at another revision.")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp)
        name = f"ClaimPier-{__version__}"
        git(
            "archive",
            "--format=zip",
            f"--prefix={name}/",
            f"--output={stage / (name + '-source.zip')}",
            "HEAD",
        )
        cmd = [sys.executable, "-m", "build", "--outdir", str(stage)]
        if not isolated:
            cmd.append("--no-isolation")
        subprocess.run(cmd, cwd=ROOT, check=True)
        if with_windows:
            windows.build(stage, cache)
        files = sorted(stage.iterdir())
        sums = stage / "SHA256SUMS.txt"
        sums.write_text(
            "".join(f"{sha256(f)}  {f.name}\n" for f in files), encoding="ascii", newline="\n"
        )
        result = []
        for path in [*files, sums]:
            target = output / path.name
            shutil.copyfile(path, target)
            result.append(target)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    parser.add_argument("--cache", type=Path, default=ROOT / "tmp" / "windows")
    parser.add_argument("--skip-windows", action="store_true")
    parser.add_argument("--no-isolation", action="store_true")
    args = parser.parse_args()
    for artifact in build(
        args.output.resolve(), args.cache, not args.skip_windows, not args.no_isolation
    ):
        print(artifact.name)
