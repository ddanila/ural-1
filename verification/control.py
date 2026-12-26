"""Instruction-boundary comparison of four independent control projections."""

import argparse
import json
import random
import struct
import subprocess
import sys
from pathlib import Path

sys.path[:0] = ["quorum", "tools"]
import cases
import runners
import era_job
import era_source
import era_data
import pfk
from cases import cpu, check, octal

OUT = Path("build/verification")
REPLAY = OUT / "replay"
MODELS = ("C", "EMURAL", "Rattle", "RTL")
SEED = 1958
HALT = 0o370000
CONTROL = ("pc", "f", "command", "stop")
REGS = ("s", "r", "omega", "phi", "writes", "io")


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def fragment(name, source, mem, start, count, limit, data=(), **kwargs):
    addresses = [*range(start, start + count), *data]
    return dict(
        cpu(name, source, [], {a: mem[a] for a in addresses}, start, limit, **kwargs),
        fragment=True,
    )


def fixtures():
    for case in cases.controls():
        key = case["id"]
        if key in (
            "idle",
            "wrap",
            "branches",
            "key-off",
            "indexed-loop",
            "stride-two",
            "modify",
            "modifier-chain",
            "self-modify",
            "overflow-stop",
            "overflow-skip",
            "loop-carry",
        ):
            if key == "branches":
                case["omega_at"] = ["0103"]
            if key.startswith("overflow"):
                case["phi_at"] = ["0101"]
            if key == "self-modify":
                case["mutable"] = True
            yield case
    yield dict(
        cpu("key-on", "K30", [0o230006, 0o220100, HALT], expected={"pc": "0103"}),
        keys=32,
    )
    yield dict(
        cpu(
            "overflow-block",
            "Z7",
            [0o024200, 0o014200, HALT],
            {0o200: 0o300000},
            mode="block",
            expected={"pc": "0103"},
        ),
        phi_at=["0101"],
    )
    for value in (0, 0o123, 0o400000000123, 0o400000000000):
        yield cpu(
            f"halt-{value:o}",
            "K33",
            [0o377422, 0o220011],
            {0o3422: value >> 18, 0o3423: value & 0o777777},
            start=0o131,
            expected={
                "pc": "0132",
                "command": "220011",
                "r": octal(value, 36),
                "stop": "halt",
            },
        )
    for n in (0, 1, 0o3777, 0o4001, 0o7776):
        yield cpu(f"count-{n:o}", "M134", [0o250000 + n, 0o240101, HALT], limit=8)
    yield cpu(
        "index-borrow",
        "M134",
        [0o250011, 0o420001],
        limit=1,
        expected={"command": "417770"},
    )
    yield cpu("modify-index", "M129", [0o250002, 0o300200, 0o600004, HALT], {0o200: 1})
    yield cpu(
        "modify-sign",
        "M129",
        [0o300200, 0o544130],
        {0o200: 0o502360},
        limit=1,
        expected={"command": "441550"},
    )
    yield cpu("marked-group", "M130", [0o250002, 0o710100], limit=1)
    rng = random.Random(SEED)
    for i in range(32):
        # Arbitrary selected words are observed, never executed.
        f = rng.randrange(4096)
        yield cpu(
            f"seed-{SEED}-{i}",
            "K32",
            [0o250000 + f, 0o300200, rng.randrange(1 << 18)],
            {0o200: rng.randrange(1 << 18)},
            limit=2,
            start=rng.choice([0o3776, 0o3777, 0o100]),
        )
    # Extract the exact contiguous command spans from the credited jobs.
    mem = pfk.job("log32", 0o1200, pfk.sources("log32"), True)[1]
    yield fragment("pfk", "M259–263", mem, 0o3662, 3, 9)
    zones, _ = era_source.encode(Path("examples/era/demo.era").read_text())
    mem = era_job.job(zones)[1]
    yield fragment("era", "Y166–196", mem, 0o2210, 8, 8)
    layout, src = era_data.prepare(
        "lookup", json.loads((era_data.ROOT / "lookup/grid.json").read_text()), False
    )
    mem = era_job.job(era_source.encode(src)[0], layout.initial)[1]
    # The grid query 010 is smaller than the second knot 023.
    yield dict(
        fragment(
            "lookup",
            "Y281–283",
            mem,
            0o2200,
            5,
            4,
            [0o77, 0o101, 0o3765, 0o3766],
            expected={"pc": "2204"},
        ),
        omega_at=["2202"],
    )


def simulate(name, vectors):
    if name == "Rattle":
        payload = b"".join(struct.pack("<10Q", *v) for v in vectors)
        stdout = subprocess.check_output(
            ["build/rattle/control"], input=payload, timeout=10
        )
        rows = list(struct.iter_unpack("<5Q", stdout))
    else:
        text = "".join(" ".join(map(str, v)) + "\n" for v in vectors)
        lines = subprocess.check_output(
            ["vvp", "build/control.vvp"], input=text, text=True, timeout=10
        ).splitlines()
        rows = [tuple(map(int, line.split())) for line in lines]
    check(len(rows) == len(vectors), "missing control vectors")
    for pc, f, active, cmd, stop in rows:
        check(
            0 <= pc < 2048
            and 0 <= f < 4096
            and 0 <= active <= 1
            and 0 <= cmd < 2**18
            and 0 <= stop <= 2,
            "invalid control output",
        )
    return rows


def project(case, name):
    mem = {int(a, 8): int(w, 8) for a, w in case["image"].items()}
    pc = int(case["entry"], 8)
    f = active = 0
    cmd = mem[pc]
    rows = []
    for i in range(case["limit"]):
        op = (cmd >> 12) & 31
        address = cmd & 2047
        key = address & 7
        selected = int(key != 0 and bool(case.get("keys", 0) & (1 << (key - 1))))
        here = octal(pc, 11)
        # Input pins for the control-only projection are supplied by the fixture.
        vector = [
            pc,
            cmd,
            f,
            active,
            int(here in case.get("omega_at", [])),
            selected,
            mem.get(address, 0),
            int(here in case.get("phi_at", [])),
            ("normal", "block", "stop").index(case["mode"]),
            0,
        ]
        # Two evaluations model the read port, without borrowing another runner's PC.
        before = simulate(name, [vector])[0]
        vector[-1] = mem.get(before[0], 0)
        pc, f, active, cmd, stop = simulate(name, [vector])[0]
        check((pc, f, active, stop) == before[:3] + before[4:], "fetch feedback")
        rows.append(
            dict(
                pc=octal(pc, 11),
                f=octal(f, 12),
                active=active,
                stored=octal(vector[-1], 18),
                command=octal(cmd, 18),
                stop=("none", "halt", "overflow")[stop],
                pins=vector,
            )
        )
        if stop:
            break
    return rows


def full(case, name):
    trace = runners.machine(name, case, False)
    rows = []
    for x in trace:
        check(x["done"], "multi-tact instruction outside control fixtures")
        row = {key: runners.encoded(key, x[key]) for key in (*CONTROL, *REGS)}
        if name == "EMURAL":
            row["stored"] = octal(x["stored"], 18)
        rows.append(row)
    return rows


def participants(case):
    names = MODELS[:2] if case.get("mutable") else MODELS
    return tuple(n for n in names if not (n == "EMURAL" and case.get("keys")))


def compare(case, traces):
    check(set(traces) == set(participants(case)), "missing control model")
    differences = []
    ids = list(traces)
    length = len(traces["C"])
    check(
        0 < length <= case["limit"] and all(len(t) == length for t in traces.values()),
        "length mismatch",
    )
    check(
        length == case["limit"] or traces["C"][-1]["stop"] != "none", "premature stop"
    )
    counts = {}
    for i in range(length):
        for field in (*CONTROL, "active", "stored", *REGS):
            eligible = [
                n
                for n in ids
                if field in CONTROL
                or field == "active"
                and n in ("RTL", "Rattle")
                or field == "stored"
                and n != "C"
                or field in REGS
                and n in ("C", "EMURAL")
            ]
            if not eligible:
                continue
            values = {n: traces[n][i][field] for n in eligible}
            check(all(v is not None for v in values.values()), "missing " + field)
            if len(eligible) > 1:
                if any(v != next(iter(values.values())) for v in values.values()):
                    differences.append(dict(step=i + 1, field=field, values=values))
                counts[field] = dict(models=eligible, steps=length)
    for k, value in case["expected"].items():
        check(traces["C"][-1][k] == value, f"expected {k}={value}")
    return counts, differences


def accepted():
    entries = json.loads(Path("evidence/disagreements.json").read_text())
    rows = [r for r in entries if r["id"].startswith("control-")]
    result = {r["id"][8:]: r for r in rows}
    check(
        len(rows) == len(result)
        and all(r["source"] and r["reason"] and r["observations"] for r in rows),
        "bad exception",
    )
    return result


def run(case):
    cases.validate(case)
    names = participants(case)
    traces = {}
    record = dict(case=case, observations=traces)
    try:
        for name in names:
            traces[name] = (full if name in ("C", "EMURAL") else project)(case, name)
        record["coverage"], differences = compare(case, traces)
        record["differences"] = differences
        record["first_divergence"] = differences[0] if differences else None
        known = accepted().get(case["id"], {})
        check(
            differences == known.get("observations", []),
            f"changed control observations {differences}",
        )
        record["status"] = known.get("status", "match")
        record["reason"] = known.get("reason")
    except Exception as exc:
        record["failure"] = str(exc)
        raise ValueError(f"{case['id']}: {exc}") from exc
    finally:
        save(REPLAY / (case["id"] + ".json"), record)
    return record


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", type=Path)
    opt = parser.parse_args()
    if opt.replay:
        old = json.loads(opt.replay.read_text())
        check(run(old["case"]) == old, "control replay changed")
        print("reproduced", old["case"]["id"])
        return
    results = []
    for case in fixtures():
        result = run(case)
        results.append(
            dict(
                id=case["id"],
                source=case["source"],
                fields=result["coverage"],
                status=result["status"],
                reason=result["reason"],
                first_divergence=result["first_divergence"],
                replay="make control-replay CASE="
                + str(REPLAY / (case["id"] + ".json")),
            )
        )
    check(len({x["id"] for x in results}) == len(results), "duplicate control case")
    check(accepted().keys() <= {r["id"] for r in results}, "obsolete split")
    save(OUT / "control.json", results)
    print(len(results), "control cases passed")


if __name__ == "__main__":
    main()
