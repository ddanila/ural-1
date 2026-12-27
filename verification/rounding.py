"""Audit the rounding hypotheses from T42, T139 and T140."""

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, "quorum")
from cases import SIGN, U, check, signed
from runners import COMMANDS, counter

ACC = (1 << 43) - 1
OUT = Path("build/timing")
C = Path(COMMANDS["C"][0])
EXACT = C.with_name("ural1-exact")


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def reference(initial, x, y):
    """Use independent floors for each selected bit, in units of 2^-41."""
    neg = (x ^ y) >= U
    shifted = [((x % U) * 64) // (1 << j) for j in range(1, 36)]
    selected = [(y >> i) & 1 for i in reversed(range(35))]
    total = initial
    partials = []
    for part, bit in zip(shifted, selected):
        if bit:
            total += ACC - part if neg else part
        # Both zero representations survive end-around addition.
        partials.append(1 + (total - 1) % ACC if total else 0)
    raw = partials[-1]
    minus = raw >> 42
    magnitude = ACC - raw if minus else raw
    rounded = ((magnitude + 32) // 64) * 64
    result = ACC - rounded if minus else rounded
    addend = initial if initial < 1 << 42 else initial - ACC
    numerator = addend * (U // 64) + signed(x) * signed(y)
    exact = (abs(numerator) + U // 2) // U
    exact = SIGN - exact if numerator < 0 else exact
    # Alternative B: truncate the whole product to six places before 05 adds S.
    cut = addend + (-1 if neg else 1) * (abs(signed(x) * signed(y)) * 64 // U)
    once = (abs(cut) + 32) // 64
    once = SIGN - once if cut < 0 else once
    return dict(
        once=once,
        shifted=shifted,
        selected=selected,
        partials=partials,
        raw=raw,
        rounded=result,
        exact=exact,
        discarded=sum((x % U) * (1 << i) * 64 % U for i in range(35) if y >> i & 1),
    )


def external_products(path):
    pending = False
    with path.open() as trace:
        for line in trace:
            if " execute " in line:
                _, _, pc, cmd = line.split()
                command = int(cmd, 8)
                pending = ((command >> 12) & 31) in (5, 6)
            elif " state " in line and pending:
                fields = line.split()
                yield int(pc, 8), command, int(fields[5], 8)
                pending = False


def audit(key, run, src):
    stage = run["stage"]
    check(stage in ("program.mem", "direct.mem", "program.upt", "reload.upt"), "stage")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        deck = folder / stage
        deck.write_text(src["deck"])
        args = [deck, "--max-tacts", str(src["budget"])]
        if src["stop_phi"]:
            args.append("--stop-phi")
        if src["tape"] is not None:
            tape = folder / "play.umt"
            tape.write_text(src["tape"])
            args += ["--magnetic", tape]
        dump = folder / "drum"
        for name, binary in (
            ("normal", C),
            ("exact", EXACT),
            ("external", COMMANDS["EMURAL"][0]),
        ):
            flags = (
                ["--trace", folder / name]
                if name == "external"
                else ["--summary", "--arithmetic", folder / name]
            )
            got = json.loads(
                subprocess.check_output(
                    [binary, *args, *flags, "--dump-drum", dump], timeout=120
                )
            )
            if name == "external":
                got["counter"] = f"{counter(int(got['counter'], 8)):04o}"
            expected = run["C" if name == "normal" else "EMURAL"]
            for field in (
                "reason",
                "printer",
                "pc",
                "S",
                "R",
                "counter",
                "command",
                "phi",
                "omega",
            ):
                check(got[field] == expected[field], f"{key} {stage} {name} {field}")
            check(
                hashlib.sha256(dump.read_bytes()).hexdigest() == expected["drum"],
                f"{key} {stage} {name} drum",
            )
        with (folder / "normal").open() as a, (folder / "exact").open() as b:
            products = external_products(folder / "external")
            for r, e in zip(map(json.loads, a), map(json.loads, b)):
                if r["op"] not in (5, 6):
                    continue
                pc, cmd, s = next(products)
                check(
                    (pc, cmd, s) == (r["pc"], r["command"], e["s"]), "EMURAL alignment"
                )
                for f in (
                    "pc",
                    "command",
                    "before_s",
                    "before_extra",
                    "factor",
                    "operand",
                ):
                    check(r[f] == e[f], f"prior divergence in {f}")
                if s == r["s"]:
                    continue
                start = (r["before_s"] * 64 + r["before_extra"]) if r["op"] == 5 else 0
                ref = reference(start, r["factor"], r["operand"])
                check(
                    ref["partials"] == r["partials"]
                    and ref["rounded"] == 64 * r["s"] + r["extra"]
                    and ref["exact"] == s,
                    "product explanation",
                )
                return dict(
                    id=key,
                    stage=stage,
                    pc=f"{pc:04o}",
                    command=f"{cmd:06o}",
                    instruction=r["instruction"],
                    tact=r["tact"],
                    initial=start,
                    factor=r["factor"],
                    operand=r["operand"],
                    guarded_s=f"{r['s']:013o}",
                    exact_s=f"{s:013o}",
                    guard=r["unrounded"] & 63,
                    reference=ref,
                    downstream=[
                        f
                        for f in ("printer", "drum", "S", "R")
                        if run["C"][f] != run["EMURAL"][f]
                    ],
                )
        raise ValueError(f"{key} {stage} no product divergence")


def main():
    rows = []
    for key in ("lib-sincos", "lib-tan", "linear"):
        replay = json.loads((Path("build/workloads") / key / "replay.json").read_text())
        for run, src in zip(replay["runs"], replay["inputs"], strict=True):
            if run["stage"] == "translate.upt":
                continue
            row = audit(key, run, src)
            rows.append(row)
            print(
                key,
                row["stage"],
                row["pc"],
                row["guarded_s"],
                row["exact_s"],
                flush=True,
            )
    check(len(rows) == 9, "incomplete workload coverage")
    save(OUT / "rounding.json", rows)


if __name__ == "__main__":
    main()
