"""Fetch the frozen arithmetic participant. Never bootstrap the compiler."""

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

from cases import check
from runners import BIN

PIN = json.loads(Path("quorum/model.json").read_text())


def verify(path):
    check(
        hashlib.sha256(path.read_bytes()).hexdigest() == PIN["sha256"],
        "Rattle model checksum mismatch",
    )


def restore():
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
