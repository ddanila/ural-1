"""Publish a small index and lazy-loadable C replay bundles for DAC."""

import json
from pathlib import Path
import ural
from workloads import LIVE, OUT, save, require, digest

dest = Path("build/software")
dest.mkdir(exist_ok=True)
catalog = []
for row in json.loads((OUT / "matrix.json").read_text()):
    key = row["id"]
    directory = OUT / key
    entry = {
        k: row[k]
        for k in ("id", "title", "source", "variant", "first_divergence", "replay")
    }
    entry["live"] = key in LIVE
    entry["result"] = str(row["observed"])[:180]
    catalog.append(entry)
    if not entry["live"]:
        continue
    runs = json.loads((directory / "runs.json").read_text())
    run = runs[-1]
    state = run["C"]
    deck = directory / run["stage"]
    require(digest(deck) == run["sha256"], key)
    if key.startswith(("lib-", "pfk-")):
        tape = deck.with_suffix(".umt")
        listing = ural.disassemble(
            *ural.parse(
                (
                    directory
                    / ("direct.mem" if key.startswith("lib") else "base1200.mem")
                ).read_text()
            )
        )
    else:
        tape = directory / "native.umt"
        listing = (
            directory
            / (
                "application.lst"
                if (directory / "application.lst").exists()
                else "program.lst"
            )
        ).read_text()
    require(digest(tape) == run["medium"], key)
    bundle = dict(
        deck=deck.read_text(),
        listing=listing,
        expected=row["expected"],
        inputs=row["input"],
        check={
            k: state[k] for k in ("pc", "printer", "drum", "tacts", "phi", "S", "R")
        },
    )
    if key.startswith("era-"):
        bundle.update(
            translate=(directory / "translate.upt").read_text(),
            recording=digest(tape),
            translateTacts=runs[0]["C"]["tacts"],
        )
    else:
        bundle["tape"] = tape.read_text()
    save(dest / (key + ".json"), bundle)
require(sum(r["live"] for r in catalog) == len(LIVE), "missing live program")
save(dest / "index.json", sorted(catalog, key=lambda r: not r["live"]))
