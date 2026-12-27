"""Check the machine time of the C core.

python3 tools/clock.py             all historical stages at eight settings, then random tapes
python3 tools/clock.py --quick     random tapes only

Every transfer that the runner logs is compared with quorum/clock.py. The
results of a historical job may not depend on tape speed, starting position or
the estimated times to start and stop a tape.
Run tools/workloads.py first; it records the stages.
"""

import argparse
import json
import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, "quorum")
import clock

RUN = Path("third_party/dac-emulation/build/ural1-run").resolve()
OUT = Path("build/clock")
SLOW, MEAN, FAST = 14_444_444, 13_000_000, 11_818_181
# Defaults, then the ends of the ranges in evidence/clock.md
LAG, COAST = (50_000_000, 25_000_000), (2, 2)
SHORT, LONG = ((23_000_000, 17_000_000), (1, 1)), ((118_000_000, 42_000_000), (6, 4))
# ns per cell, starting position, then lag and coast of the punched and magnetic tape
SETTINGS = [
    (MEAN, 0, LAG, COAST),
    (FAST, 0, LAG, COAST),
    (SLOW, 0, LAG, COAST),
    (MEAN, 4_999_999, *SHORT),
    (MEAN, 0, *LONG),
    (MEAN, 0, (0, 0), (0, 0)),
    (12_345_678, 7_654_321_987, *SHORT),
    (13_700_001, 33_333_333_333, *LONG),
]
FIELDS = "reason pc phi omega S R counter command tacts printer".split()


def check(runs, fault=None):
    """Differences and number of transfers. Each run is one continuous log."""
    results = [clock.check(lines, fault, one_run=True) for lines in runs]
    return [f for faults, _ in results for f in faults], sum(count for _, count in results)


def execute(args, cell, start, lag, coast, tmp):
    log = tmp / "transfers"
    state = json.loads(
        subprocess.check_output(
            [RUN, *args, "--summary", "--elapsed", "--transfers", log]
            + ["--cell-time", str(cell), "--tape-start", str(start)]
            + ["--tape-lag", "%d,%d" % lag, "--tape-coast", "%d,%d" % coast],
            timeout=120,
        )
    )
    return state, log.read_text().splitlines()


def stage(data):
    """One recorded stage at every setting."""
    name, src, suffix = data
    rows, lines, left = [], [], [0, 0]
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        deck, dump = tmp / ("deck" + suffix), tmp / "dump"
        deck.write_text(src["deck"])
        args = [deck, "--max-tacts", str(src["budget"])]
        if src["stop_phi"]:
            args.append("--stop-phi")
        if src["tape"] is not None:
            (tmp / "play.umt").write_text(src["tape"])
            args += ["--magnetic", tmp / "play.umt"]
        args += ["--magnetic-write", "--dump-magnetic", dump] if src["recording"] else ["--dump-drum", dump]
        for setting in SETTINGS:
            state, log = execute(args, *setting, tmp)
            rows.append(({k: state[k] for k in FIELDS}, dump.read_text(), state["elapsed"], state["tacts"]))
            lines.append(log)
            if setting == SETTINGS[0]:
                fields = [dict(f.split("=") for f in line.split()[1:]) for line in log]
                fields = [f for f in fields if f["kind"] != "record"]
                left = [sum(f["s"] != f["words"][:12] for f in fields), sum(int(f["r"]) > 0 for f in fields)]
    faults, count = check(lines)
    changed = [
        [SETTINGS[i], [k for k in FIELDS if row[0][k] != rows[0][0][k]] + ["memory"] * (row[1] != rows[0][1])]
        for i, row in enumerate(rows)
        if row[:2] != rows[0][:2]
    ]
    return name, count, faults, changed, [r[2] for r in rows], rows[0][3], left


def random_program(rng):
    """Recordings and inputs from a drum image, over the whole address range."""
    zones = rng.sample([*range(1, 0o200), *range(0o1000, 0o1200)], 3)
    code, held = [], {}
    for z in zones:
        held[z] = rng.randint(4, 40)
    for _ in range(6):
        z = rng.choice(zones)
        full, record = rng.randrange(2), rng.randrange(2)
        size = rng.randint(1, 20 if record else held[z] * 2 >> full)
        first = rng.randrange(0o100, 0o3700 - size * 2)  # full and odd moves odd halves
        code += [0o310000 | full << 11 | first, (3 if record else 2) << 12 | z]
        code.append(full << 11 | first + (size - 1) * (1 + full))
        if record:
            held[z] = max(1, size * (1 + full) // 2)
    code.append(0o370000)
    image = "entry 0000\n" + "".join(f"{a:04o} {w:06o}\n" for a, w in enumerate(code))
    image += "".join(f"{a:04o} {rng.randrange(1 << 18):06o}\n" for a in range(0o100, 0o4000))
    tape = ""
    for z in sorted(zones):
        tape += f"zone {z:04o}\n" + "".join(f"{rng.randrange(1 << 36):012o}\n" for _ in range(40))
    return image, tape


def random_tapes(seed, count):
    rng, lines = random.Random(seed), []
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        for _ in range(count):
            image, tape = random_program(rng)
            (tmp / "a.mem").write_text(image)
            (tmp / "a.umt").write_text(tape)
            cell = rng.choice((FAST, MEAN, SLOW, rng.randint(FAST, SLOW)))
            args = [tmp / "a.mem", "--max-tacts", "5000", "--magnetic", tmp / "a.umt", "--magnetic-write"]
            args += ["--dump-magnetic", tmp / "out"]
            lag = tuple(rng.choice((0, rng.randrange(120_000_000))) for _ in range(2))
            coast = tuple(rng.randrange(8) for _ in range(2))
            lines.append(execute(args, cell, rng.randrange(10**11), lag, coast, tmp)[1])
    return lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--workloads", type=Path, default=Path("build/workloads"))
    options = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    problems = []
    report = dict(settings=SETTINGS, jobs={})

    lines = random_tapes(1, 500)
    faults, count = check(lines)
    problems += faults
    report["random"] = dict(transfers=count, differences=len(faults))
    print(count, "random transfers,", len(faults), "differences")
    caught = {}
    for fault in clock.FAULTS:
        # Aimed cases as well, since some faults show only at rare moments.
        aimed = [[clock.log_line(*c)] for c in clock.cases(7, 400)]
        caught[fault] = len(check([*lines, *aimed], fault)[0])
        if not caught[fault]:
            problems.append(f"fault {fault} not detected")
    report["faults"] = caught
    print(sum(map(bool, caught.values())), "of", len(caught), "deliberate faults detected")

    if not options.quick:
        jobs = []
        for path in sorted(options.workloads.glob("*/replay.json")):
            data = json.loads(path.read_text())
            for run, src in zip(data["runs"], data["inputs"], strict=True):
                jobs.append((data["id"], src, Path(run["stage"]).suffix))
        with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) // 2)) as pool:
            for name, count, faults, changed, elapsed, tacts, left in pool.map(stage, jobs):
                job = report["jobs"].setdefault(name, dict(stages=0, transfers=0, seconds=[0] * len(SETTINGS), tacts=0, next_in_s=0, rows_in_r=0, changed=[]))
                job["stages"] += 1
                job["transfers"] += count
                job["tacts"] += tacts
                job["next_in_s"] += left[0]
                job["rows_in_r"] += left[1]
                job["seconds"] = [a + b / 1e9 for a, b in zip(job["seconds"], elapsed)]
                job["changed"] += changed
                problems += [f"{name}: {f}" for f in faults]
        moved = {k: v["changed"] for k, v in report["jobs"].items() if v["changed"]}
        print(len(report["jobs"]), "jobs,", len(jobs), "stages,", sum(v["transfers"] for v in report["jobs"].values()), "transfers at", len(SETTINGS), "settings")
        for name, change in moved.items():
            print(name, "depends on tape timing:", change[:3])
        if len(report["jobs"]) != 105:
            problems.append("run tools/workloads.py first")
        problems += [f"{name} depends on tape timing" for name in moved]
    (OUT / "report.json").write_text(json.dumps(report, indent=1) + "\n")
    print(*problems[:10], sep="\n", end="\n" if problems else "")
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
