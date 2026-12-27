"""Run the manual’s worked examples on the C core."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

from catalog import ISA, ROOT
from isa_entries import ENTRIES, PROGRAMS

CORE = ROOT / "third_party/dac-emulation/build/ural1-run"
IDLE = ("27", "33", "35", "36")


def direct(raw):
    """Direct code of the 37-bit modified ones’ complement accumulator."""
    sign, over = raw >> 36, raw >> 35 & 1
    if sign != over:
        return f"overflow {raw:013o}"
    low = raw & (1 << 35) - 1
    return f"{sign << 35 | (low ^ (1 << 35) - 1 if sign else low):012o}"


def run(memory, *options, tape=None, budget=60):
    with tempfile.TemporaryDirectory() as folder:
        image = Path(folder) / "image.mem"
        cells = "".join(f"{int(a, 8):04o} {x}\n" for a, x in sorted(memory.items()))
        image.write_text("entry 0100\n" + cells)
        if tape:
            path = Path(folder) / "tape.umt"
            path.write_text(tape)
            options += ("--magnetic", str(path))
        done = subprocess.run(
            [CORE, image, "--max-tacts", str(budget), *options], capture_output=True, text=True, check=True
        )
    return [json.loads(line) for line in done.stdout.splitlines()]


def full(memory, address, word):
    memory[f"{address:04o}"], memory[f"{address + 1:04o}"] = word[:6], word[6:]


def visible(row):
    return {
        "S": direct(row["s"]), "R": f"{row['r']:012o}", "w": row["omega"], "phi": row["phi"],
        "F": f"{row['f']:04o}", "PC": f"{row['pc']:04o}", "stop": row["stop"],
    }  # fmt: skip


def example(op, word):
    """Set the state with ordinary commands at 0100 and 0101, then run 0102."""
    entry = ENTRIES.get(op) or ENTRIES["00"]
    before, after = entry["before"], entry["after"]
    memory, options = {}, []
    full(memory, 0o400, before.get("M", "0" * 12))
    memory["0102"] = word
    if "F" in before:
        memory["0101"] = f"25{int(before['F'], 8) ^ 0o7777:04o}"
    elif "S" in before:
        full(memory, 0o420, before["S"])
        full(memory, 0o422, before["R"])
        memory |= {"0100": "024420", "0101": "174422"}
    if "key" in before:
        options = ["--keys", str(1 << before["key"] - 1)]
    for name, address in (("next", "0103"), ("last", "0104")):
        if name in before:
            memory[address] = before[name]
    tape = None
    if "zone" in before:
        tape = f"zone {before['next'][2:]}\n" + "".join(w + "\n" for w in before["zone"])
    rows = run(memory, *options, tape=tape)
    start = next(i for i, r in enumerate(rows) if r["origin"] == 0o102)
    first = rows[start - 1]
    mine = [r for r in rows if r["origin"] == 0o102]
    end = next(i for i, r in enumerate(mine) if r["done"])
    mine, last = mine[: end + 1], mine[end]
    was, now = visible(first), visible(last)
    for key in ("S", "R", "w", "F"):
        assert was[key] == before.get(key, was[key]), (op, "before", key, was[key])
    lost = {"S", "R"} if op == "31" else set()
    want = was | {"PC": "0103", "phi": 0, "stop": "none"}
    want |= {k: v for k, v in after.items() if k in want}
    for key in want.keys() - lost:
        assert now[key] == want[key], (op, key, "core", now[key], "manual", want[key])
    if entry["tacts"]:
        assert len(mine) == entry["tacts"], (op, "tacts", len(mine))
    if "command" in after:
        assert f"{last['command']:06o}" == after["command"], (op, f"{last['command']:06o}")
    writes = {a: x for r in mine for a, x in r["writes"]}
    want = {}
    for i, value in enumerate(after.get("drum", [after["M"]] if "M" in after else [])):
        want |= {0o400 + 2 * i: int(value[:6], 8), 0o401 + 2 * i: int(value[6:], 8)}
    assert writes == want, (op, "writes", writes, want)
    io = [[kind, f"{x:012o}"] for r in mine for kind, x in r["io"]]
    assert io == ([after["io"]] if "io" in after else []), (op, io)


def program(name, case):
    rows = run({a: w for a, w, *_ in case["lines"]} | case["data"])
    last = rows[-1]
    printed = [f"{x:012o}" for r in rows for kind, x in r["io"] if kind == "print"]
    got = [last["stop"], direct(last["s"]), printed, f"{last['pc']:04o}", len(rows)]
    assert got == ["halt", case["S"], case["printed"], case["pc"], case["tacts"]], (name, got)


def words():
    """Check that each printed command word matches its printed source line."""
    code = {r["en"]: r["op"] for r in ISA}
    for case in PROGRAMS.values():
        for _, word, source, *_ in case["lines"]:
            name, _, operand = source.partition(" ")
            op = int(code[name.lstrip("-")], 8) | (0o40 if name[0] == "-" else 0)
            assert word == f"{op << 12 | int(operand or '0', 8):06o}", source


def main():
    assert set(ENTRIES) | set(IDLE) == {r["op"] for r in ISA}
    failures = []
    checks = [(op, lambda op=op, e=e: example(op, e["word"])) for op, e in ENTRIES.items()]
    checks += [(op, lambda op=op: example(op, op + "0000")) for op in IDLE]
    checks += [(name, lambda n=name, c=case: program(n, c)) for name, case in PROGRAMS.items()]
    checks.append(("words", words))
    for name, check in checks:
        try:
            check()
        except AssertionError as error:
            failures.append(f"{name}: {error}")
    print("\n".join(failures) or "Every worked example agrees with the C core.")
    return bool(failures)


if __name__ == "__main__":
    sys.exit(main())
