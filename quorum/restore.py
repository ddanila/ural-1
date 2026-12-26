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


def inputs(component=""):
    """Digest of the files that determine the released executable."""
    files = [".bazelversion", "BUILD.bazel", "MODULE.bazel", "MODULE.bazel.lock"]
    root = ROOT / component
    if component:
        files.append(component + "/BUILD.bazel")
    for folder in ("proofs", "specs", "src"):
        files += [str(p.relative_to(ROOT)) for p in (root / folder).iterdir()]
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(name.encode() + b"\0" + (ROOT / name).read_bytes() + b"\0")
    return digest.hexdigest()


def restore(component=""):
    path = Path("build/rattle") / component if component else BIN
    pin = (
        json.loads(Path(f"quorum/{component}-model.json").read_text())
        if component
        else PIN
    )
    check(
        inputs(component) == pin["inputs"],
        f"Rattle source differs from {pin['tag']}. Publish a new runner and update the pin.",
    )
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
    choices = parser.add_mutually_exclusive_group()
    for name in ("control", "product"):
        choices.add_argument(
            "--" + name, dest="component", action="store_const", const=name, default=""
        )
    restore(parser.parse_args().component)
