"""Run the division loop read from the film of a real Ural-1 on the C core.

The film shows register digits 34-11 and the command counter. Digits it does
not show are filled in as evidence/film.md explains. Everything named SEEN
comes from the film.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ural

SIGN = 1 << 35
# Dividend and divisor of each group, sign and 35 digits in octal.
GROUPS = [
    ("040400400000", "200000000000"),
    ("120000000000", "312305410000"),
    ("500000000000", "777777777777"),
    ("542731060000", "756050010000"),
    ("340000000000", "261344250000"),
    ("000203044000", "000406110000"),
]
# Lamps 21, 17 and 15-11 of R are too weak or noisy to compare.
READABLE = [d for d in range(34, 15, -1) if d not in (21, 17)]
SEEN_EXPECTED = [
    {34, 28, 19},
    {34, 33, 30, 28, 25, 24, 20, 18},
    {34},
    {34, 33, 31, 29, 26, 24, 23, 22, 19, 18},
    {34, 29, 28, 25, 23, 20, 19, 18},
    set(),
]
SEEN_COUNTER = []
for first in (0o220, 0o226, 0o234, 0o242, 0o250, 0o256):
    SEEN_COUNTER += [first] * 4 + [first + 1, first + 2, first + 4, first + 5]
SEEN_COUNTER += [0o216, 0o217]
# Lamp phi in tacts counted from the first division tact of the loop.
SEEN_OVERFLOW = {4}


def source(quotients):
    # Only the counter, the division and the shape of the loop are read from
    # the film. The checking commands are a guess that fits the lamps.
    lines = [".org 0216", ".entry 0216"]
    for i in range(6):
        cell = 0o5000 + 6 * i
        lines += [
            f"02 {cell:04o}",
            f"07 {cell + 2:04o}",
            f"14 {cell + 4:04o}",
            "13 5100",
            f"21 {0o224 + 6 * i:04o}",
            "37 0000",
        ]
    lines += ["02 5100", "22 0216", ".org 1000"]
    for (a, b), q in zip(GROUPS, quotients):
        lines += [f".word {a}", f".word {b}", f".word {q:012o}"]
    return "\n".join(lines + [".org 1100", ".word 000000000000"]) + "\n"


def run(runner, quotients, tacts):
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / "film.mem"
        log = Path(tmp) / "arithmetic.jsonl"
        image.write_text(ural.image(*ural.assemble(source(quotients))[:2]))
        out = subprocess.run(
            [runner, image, "--max-tacts", str(tacts), "--block-phi", "--arithmetic", log],
            capture_output=True, text=True, check=True,
        ).stdout
        return [json.loads(x) for x in out.splitlines()], [
            json.loads(x) for x in log.read_text().splitlines()
        ]


def quotients(runner):
    found = [0] * 6
    for i in range(6):
        _, log = run(runner, found, 60)
        s = next(x["s"] for x in log if x["pc"] == 0o217 + 6 * i and x["phase"] == 4)
        found[i] = SIGN | ~s & (SIGN - 1) if s >> 36 else s & (SIGN - 1)
    return found


def main(runner):
    found = quotients(runner)
    for i, (q, seen) in enumerate(zip(found, SEEN_EXPECTED)):
        lit = {d for d in READABLE if q >> (d - 1) & 1}
        assert lit == seen, (i, sorted(lit), sorted(seen))
    trace, _ = run(runner, found, 151)
    assert len(trace) == 151 and all(t["stop"] == "none" for t in trace)
    # The first command loads. The division of group 0 follows it.
    for start in (1, 51, 101):
        # At И1 the counter lamps move to the next address, or to the target
        # of a jump that is taken (B313 p. 166). 07 keeps them for four tacts
        # (B321 p. 178, B322 p. 180).
        lamps = [
            t["origin"] + 1 if t["decoder"] == 7 else t["pc"]
            for t in trace[start : start + 50]
        ]
        assert lamps == SEEN_COUNTER, start
    states = [(t["pc"], t["s"], t["r"], t["phi"]) for t in trace]
    assert states[1:51] == states[51:101] == states[101:151]
    assert states[1:51] != states[2:52]
    overflow = {i // 8 for i, s in enumerate(states[1:49]) if s[3]}
    assert overflow == SEEN_OVERFLOW
    assert [i % 8 for i, s in enumerate(states[1:49]) if s[3]] == [0, 1, 2, 3]
    print("film loop: 50 tacts, 6 quotients and overflow agree with the lamps")


if __name__ == "__main__":
    main(sys.argv[1])
