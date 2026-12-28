"""Publish the browser runtime, independent of the DAC checkout."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from runners import DAC

root = Path("build/media")
shutil.copyfile(DAC / "build/ural1.wasm", root / "ural1.wasm")
manifest = {
    "abi": 1,
    "core": subprocess.check_output(
        ["git", "-C", DAC, "rev-parse", "HEAD"], text=True
    ).strip(),
    "compiler": subprocess.check_output(
        ["emcc", "-v"], stderr=subprocess.STDOUT, text=True
    ).splitlines()[0],
    "sha256": {
        f: hashlib.sha256((root / f).read_bytes()).hexdigest()
        for f in [
            "ural1.wasm",
            "visitor.upt",
            "roundtrip.upt",
            "playback.upt",
            "film.upt",
            "guide-add.upt",
            "guide-loop.upt",
        ]
    },
}
(root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
# Retain a small native oracle for DAC's browser checks.
trace = subprocess.check_output(
    [DAC / "build/ural1-run", root / "visitor.upt", "--max-tacts", "5000"], text=True
)
rows = [json.loads(line) for line in trace.splitlines()]
assert rows[-1]["stop"] == "halt"
drum = [0] * 2048
for row in rows:
    for a, v in row["writes"]:
        drum[a] = v
data = {
    "checkpoints": {
        i + 1: r for i, r in enumerate(rows) if i in (0, 7, 980) or i >= len(rows) - 9
    },
    "drum": {i: v for i, v in enumerate(drum) if v},
    "printer": [e for r in rows for e in r["io"]],
}
Path("build/visitor.json").write_text(json.dumps(data, indent=2) + "\n")
