"""Fetch the frozen Rattle participant. Never bootstrap the compiler."""

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from cases import check
from runners import BIN

ROOT = Path("formal/rattle")
PIN = json.loads(Path("quorum/model.json").read_text())


def verify(path, pin=PIN):
    check(
        hashlib.sha256(path.read_bytes()).hexdigest() == pin["sha256"],
        "Rattle model checksum mismatch",
    )


def inputs(control=False):
    """Digest of the files that determine the released executable."""
    files = [".bazelversion", "BUILD.bazel", "MODULE.bazel", "MODULE.bazel.lock"]
    root = ROOT / "control" if control else ROOT
    if control:
        files.append("control/BUILD.bazel")
    for folder in ("proofs", "specs", "src"):
        files += [str(p.relative_to(ROOT)) for p in (root / folder).iterdir()]
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(name.encode() + b"\0" + (ROOT / name).read_bytes() + b"\0")
    return digest.hexdigest()


def restore(control=False):
    path = Path("build/rattle/control") if control else BIN
    pin = json.loads(Path("quorum/control-model.json").read_text()) if control else PIN
    check(inputs(control) == pin["inputs"],
          f"Rattle source differs from {pin['tag']}. Publish a new runner and update the pin.")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            target = Path(tmp) / "ural"
            url = f"https://github.com/ddanila/ural-1/releases/download/{pin['tag']}/{pin['asset']}"
            subprocess.run(
                ["curl", "-fsSL", "--retry", "3", "-o", target, url], check=True
            )
            verify(target, pin)
            target.chmod(0o755)
            target.replace(path)
    verify(path, pin)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--control", action="store_true")
    restore(parser.parse_args().control)
