"""Fetch the frozen arithmetic participant. Never bootstrap the compiler."""

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from cases import check
from runners import BIN

ROOT = Path("formal/rattle")
PIN = json.loads(Path("quorum/model.json").read_text())


def verify(path):
    check(
        hashlib.sha256(path.read_bytes()).hexdigest() == PIN["sha256"],
        "Rattle model checksum mismatch",
    )


def inputs():
    """Digest of the files that determine the released executable."""
    files = [".bazelversion", "BUILD.bazel", "MODULE.bazel", "MODULE.bazel.lock"]
    for folder in ("proofs", "specs", "src"):
        files += [str(p.relative_to(ROOT)) for p in (ROOT / folder).iterdir()]
    digest = hashlib.sha256()
    for name in sorted(files):
        digest.update(name.encode() + b"\0" + (ROOT / name).read_bytes() + b"\0")
    return digest.hexdigest()


def restore():
    check(
        inputs() == PIN["inputs"],
        "Rattle source differs from the release. Publish a new one and update quorum/model.json",
    )
    if not BIN.exists():
        BIN.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=BIN.parent) as tmp:
            target = Path(tmp) / "ural"
            url = f"https://github.com/ddanila/ural-1/releases/download/{PIN['tag']}/{PIN['asset']}"
            subprocess.run(
                ["curl", "-fsSL", "--retry", "3", "-o", target, url], check=True
            )
            verify(target)
            target.chmod(0o755)
            target.replace(BIN)
    verify(BIN)


if __name__ == "__main__":
    restore()
