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


def load():
    start, mem = ural.assemble(Path("examples/film/division-test.asm").read_text())[:2]
    return start, mem


def run(runner, start, mem, tacts):
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / "film.mem"
        log = Path(tmp) / "arithmetic.jsonl"
        image.write_text(ural.image(start, mem))
        out = subprocess.run(
            [runner, image, "--max-tacts", str(tacts), "--block-phi", "--arithmetic", log],
            capture_output=True, text=True, check=True,
        ).stdout
        return [json.loads(x) for x in out.splitlines()], [
            json.loads(x) for x in log.read_text().splitlines()
        ]


def main(runner):
    start_address, mem = load()
    trace, log = run(runner, start_address, mem, 151)
    assert len(trace) == 151 and all(t["stop"] == "none" for t in trace)
    for i, seen in enumerate(SEEN_EXPECTED):
        s = next(x["s"] for x in log if x["pc"] == 0o217 + 6 * i and x["phase"] == 4)
        assert not s >> 36
        lit = {d for d in READABLE if s >> (d - 1) & 1}
        assert lit == seen, (i, sorted(lit), sorted(seen))
        # A wrong answer must reach the stop, so the test does test something.
        cell = 0o304 + 6 * i
        broken, _ = run(runner, start_address, mem | {cell + 1: mem[cell + 1] ^ 1}, 60)
        assert broken[-1]["stop"] == "halt" and broken[-1]["origin"] == 0o223 + 6 * i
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
