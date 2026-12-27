"""Process adapters. No shared CPU code or state between participants."""

import json
import os
import struct
import subprocess
import tempfile
from pathlib import Path

from cases import DURATION, WIDTH, check, octal, validate
from tacts import fold

DAC = Path("third_party/dac-emulation")
EM = Path(os.environ.get("EMURAL", "../emural")).resolve()
BIN = Path(os.environ.get("URAL_RATTLE", "build/rattle/ural"))
COMMANDS = {
    "C": [DAC / "build/ural1-run"],
    "EMURAL": [EM / "build/ural-run"],
    "RTL": ["vvp", "build/ural.vvp"],
    "Rattle": [BIN],
}
ALU = ("s", "r", "extra", "omega", "phi")
CORE = (*WIDTH, "done", "stop", "writes", "io")


def encoded(field, val):
    if field in WIDTH:
        rep = octal(val, WIDTH[field])
        return val if WIDTH[field] == 1 else rep
    if field == "writes":
        return [[octal(a, 11), octal(x, 18)] for a, x in val]
    if field == "io":
        return [[kind, octal(x, 36)] for kind, x in val]
    if field == "done":
        octal(val, 1)
    if field == "stop":
        check(val in ("none", "halt", "overflow", "unsupported"), "invalid stop")
    return val


def halves(addr, x):
    return [[addr, x >> 18], [addr + 1, x & 0o777777]]


def counter(f):
    """EMURAL keeps all ones after the last pass, where the counter clears.

    The value occurs in no other state. See loop-end-counter in the register.
    """
    return 0 if f & 0o3777 == 0o3777 else f


def external(trace, summary, entry):
    """State follows fetch. The pending command identifies the *next* step."""
    final = json.loads(summary)
    rows = []
    writes = []
    io = []
    for line in trace.read_text().splitlines():
        tick, event, *rest = line.split()
        if event == "execute":
            pc, cmd = [int(v, 8) for v in rest]
            check(pc == entry, "unexpected EMURAL PC")
        if event == "write":
            addr, value = [int(v, 8) for v in rest]
            writes.extend(
                halves(addr & ~1, value)
                if cmd & 0o4000
                else [[addr, value & 0o777777 if addr & 1 else value >> 18]]
            )
        if event == "result":
            io.append(["print", int(rest[1], 8)])
        if event == "feed":
            io.append(["feed", 0])
        if event != "state":
            continue
        check(int(tick) == len(rows) + 1, "EMURAL tact gap")
        entry, command, _decoder, s, r, status, phase, _reason, _original, f = [
            int(x, 8) for x in rest
        ]
        rows.append(
            {
                "pc": entry,
                "stored": _original,
                "command": command,
                "s": s,
                "r": r,
                "omega": status & 1,
                "phi": (status >> 1) & 1,
                "f": counter(f),
                "done": int(phase == 0),
                "writes": writes,
                "io": io,
                "stop": "none",
            }
        )
        writes, io = [], []
    check(len(rows) == final["tacts"] and rows, "EMURAL incomplete trace")
    last = rows[-1]
    if final["reason"] != "limit":
        last["stop"] = final["reason"]
    for field, key in (
        ("s", "S"),
        ("r", "R"),
        ("pc", "pc"),
        ("f", "counter"),
        ("command", "command"),
    ):
        value = int(final[key], 8)
        check(
            last[field] == (counter(value) if field == "f" else value),
            "terminal trace disagreement " + key,
        )
    for field in ("omega", "phi"):
        check(last[field] == final[field], "terminal flag disagreement")
    check(
        ["" if k == "feed" else f"{x:012o}" for row in rows for k, x in row["io"]]
        == final["printer"],
        "printer mismatch",
    )
    return rows


def invoke(name, args, interrupt, data=None):
    if interrupt:
        # Hold the runner before it starts, or a fast one ends before the kill.
        args = ["sh", "-c", 'kill -STOP $$; exec "$@"', "sh", *args]
    with subprocess.Popen(
        args,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=data is None,
    ) as proc:
        if interrupt:
            proc.kill()
        try:
            stdout, stderr = proc.communicate(data, timeout=8)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.communicate()
            raise
        check(
            proc.returncode >= 0, f"{name} runner stopped by signal {-proc.returncode}"
        )
        return subprocess.CompletedProcess(args, proc.returncode, stdout, stderr)


def machine(name, case, interrupt):
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "machine.mem"
        trace = path.with_suffix(".log")
        dump = path.with_suffix(".end")
        path.write_text(
            "entry "
            + case["entry"]
            + "\n"
            + "".join(a + " " + v + "\n" for a, v in sorted(case["image"].items()))
        )
        # Limits count tacts without the idle ones and the second one of 30.
        # The C core takes at most one of these per counted tact.
        limit = case["limit"] * (2 if name == "C" else 1)
        args = [*COMMANDS[name], path, "--max-tacts", str(limit)]
        if case.get("keys"):
            check(name == "C", "key input unavailable")
            args += ["--keys", str(case["keys"])]
        if case["mode"] != "normal":
            args.append("--" + case["mode"] + "-phi")
        if name == "EMURAL":
            args.extend(["--trace", trace, "--dump-drum", dump])
        p = invoke(name, args, interrupt)
        if name == "C":
            p.check_returncode()
            rows = [json.loads(s) for s in p.stdout.splitlines()]
            rows = fold(rows, case.get("keys", 0), case["mode"] == "block")
            return rows[: case["limit"]]
        check(p.returncode in (0, 2, 3), p.stderr or "EMURAL failed")
        rows = external(trace, p.stdout, int(case["entry"], 8))
        memory = [0] * 2048
        for addr, w in case["image"].items():
            memory[int(addr, 8)] = int(w, 8)
        for row in rows:
            for a, x in row["writes"]:
                memory[a] = x
        actual = [None] * 2048
        for line in dump.read_text().splitlines()[1:]:
            a, x = line.split()
            actual[int(a, 8)] = int(x, 8)
        check(actual == memory, "EMURAL write trace does not reproduce drum")
        return rows


def arithmetic(name, case, interrupt):
    pairs = [(int(op, 8), int(x, 8)) for op, x in case["program"]]
    binary = name == "Rattle"
    buf = b"".join(
        struct.pack("<QQ", op, x) if binary else f"{op} {x}\n".encode()
        for op, x in pairs
    )
    process = invoke(name, COMMANDS[name], interrupt, buf)
    process.check_returncode()
    out = process.stdout
    tuples = (
        struct.iter_unpack("<6Q", out)
        if binary
        else (map(int, line.split()) for line in out.splitlines())
    )
    rows = []
    for i, (op, x) in enumerate(pairs):
        ticks = DURATION.get(op, 1)
        for j in range(ticks):
            values = next(tuples, None)
            check(values is not None, "missing arithmetic tact")
            row = dict(zip((*ALU, "store"), values, strict=True))
            w = row.pop("store")
            if op == 0o15 and j == ticks - 1:
                row["writes"] = halves(0o400 + 2 * i, w)
            else:
                check(w == 0, "unexpected arithmetic write")
            rows.append(row)
    check(next(tuples, None) is None, "extra arithmetic tact")
    return rows


def run(name, case, interrupt=False):
    image = validate(case)
    core = name in ("C", "EMURAL")
    rows = (
        machine(name, image, interrupt) if core else arithmetic(name, case, interrupt)
    )
    check(0 < len(rows) <= image["limit"], "missing or extra tacts")
    if core:
        check(
            rows[-1]["stop"] != "none" or len(rows) == image["limit"],
            "runner stopped early",
        )
        if "program" in case:
            check(len(rows) == image["limit"], "incomplete arithmetic program")
    for row in rows:
        for field in CORE if core else ALU:
            if field == "extra" and name == "EMURAL":
                continue
            check(field in row, f"missing {field}")
    return [{k: encoded(k, v) for k, v in row.items()} for row in rows]
