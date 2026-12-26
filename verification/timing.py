"""Reconcile sampled arithmetic state with the TU2 clock without changing execution."""

import argparse
import json
import random
import struct
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

sys.path.insert(0, "quorum")
import runners
from cases import SEED, SIGN, U, arithmetic, arithmetic_cases, check, validate
from drum import REV, clock, schedule
from rounding import ACC, OUT, C, reference, save


def product_trace(inputs):
    wire = b"".join(struct.pack("<3Q", *v) for v in inputs)
    raw = subprocess.check_output(["build/rattle/product"], input=wire, timeout=20)
    rows = list(struct.iter_unpack("<106Q", raw))
    check(len(rows) == len(inputs), "missing Rattle product")
    return rows


def capture(case):
    img = validate(case)
    with tempfile.TemporaryDirectory() as d:
        mem = Path(d) / "input.mem"
        events = Path(d) / "events"
        mem.write_text(
            "entry "
            + img["entry"]
            + "\n"
            + "".join(a + " " + v + "\n" for a, v in sorted(img["image"].items()))
        )
        subprocess.run(
            [
                C,
                mem,
                "--max-tacts",
                str(img["limit"]),
                "--block-phi",
                "--arithmetic",
                events,
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            timeout=10,
        )
        c = [json.loads(line) for line in events.read_text().splitlines()]
    ops = [(int(o, 8), int(x, 8)) for o, x in case["program"]]
    buf = "".join(f"{o} {x}\n" for o, x in ops)
    out = subprocess.check_output(
        ["vvp", "build/product.vvp"], input=buf, text=True, timeout=20
    )
    rtl = [list(map(int, l.split())) for l in out.splitlines()]
    check(all(len(x) == 9 for x in rtl), "RTL trace fields")
    em = runners.machine("EMURAL", img, False)
    rat = runners.arithmetic("Rattle", case, False)
    check(len(em) == len(rat) == img["limit"], "incomplete architectural trace")
    check(
        [x["tact"] for x in c]
        == [
            i + 1
            for i, (op, _) in enumerate(
                (pair for pair in ops for _ in range(4 if pair[0] == 7 else 1))
            )
            if op in (5, 6, 7)
        ],
        "missing C events",
    )
    return c, iter(rtl), em, rat


def steps(stream, op, phase, numbers):
    rows = []
    for step in numbers:
        row = next(stream, None)
        check(
            row and row[:3] == [op, phase, step],
            f"RTL event order {op} {phase} {step}: {row}",
        )
        rows.append(row)
    return rows


def check_product(c, rtl, wire, initial, x, y):
    ref = reference(initial, x, y)
    check(c["s"] - (c["unrounded"] >> 6) == c["correction"], "C rounding correction")
    check(c["factor"] == x and c["operand"] == y, "operand mismatch")
    # C retains sign parity for 06 zero by zero after the final shift.
    before = (
        ACC if c["op"] == 6 and not (x % U or y % U) and (x ^ y) >= U else ref["raw"]
    )
    check(
        c["partials"] == ref["partials"] and c["unrounded"] == before,
        "C partial products",
    )
    check(
        [(r[3] << 6) + r[5] for r in rtl[1:36]] == ref["partials"],
        "RTL partial products",
    )
    check(
        [((r[4] % U) << 6) + r[8] for r in rtl[1:36]] == ref["shifted"],
        "RTL shifted magnitude",
    )
    check(
        list(wire[:105:3]) == ref["shifted"]
        and list(wire[1:105:3]) == ref["selected"]
        and list(wire[2:105:3]) == ref["partials"],
        "Rattle partial products",
    )
    check(wire[-1] == ref["rounded"] == 64 * rtl[-1][3] + rtl[-1][5], "rounded product")
    check(0 <= ref["discarded"] < 29 * U, "discard bound")
    return ref


def encoded(x):
    return ((SIGN - x % U) if x >= U else x) * 64 + (63 if x >= U else 0)


def cases_for_timing():
    for c in arithmetic_cases(32):
        if (
            c["id"]
            in (
                "accumulate",
                "one-seventh",
                "thirteen-sixteenths",
                "mul-zero",
                "mac-zero",
                "round-down",
                "round-up",
                "below-unit",
            )
            or c["id"].startswith(("decimal-", "guard-", "div-equal", "div-above"))
            or (c["id"].startswith("seed-") and c["program"][-1][0] in ("05", "06"))
        ):
            yield c
    for name, x, y in [
        ("near", 3, 5726623062),
        ("reverse", 5726623062, 3),
        ("max", U - 1, U - 1),
    ]:
        yield arithmetic(name, "T45", [(2, x), (6, y)])
    for a in (0, U):
        for b in (0, U):
            for x, y in ((a + 3, b), (a, b + 3), (a, b)):
                yield arithmetic(f"zero-{x:o}-{y:o}", "Y213", [(2, x), (6, y)])
    yield arithmetic(
        "single-cut",
        "T45",
        [(2, 0o031237154450), (15, 0o124541131573), (5, 0o402126460614)],
    )
    yield arithmetic(
        "cancel-product", "T45", [(2, U // 4), (15, U + U // 2), (5, U // 2)]
    )
    yield arithmetic("excess-product", "T45", [(2, U - 1), (15, U - 1), (5, U - 1)])


def measure(case):
    c, stream, em, rat = capture(case)
    op = c[0]["op"]
    events = []
    for phase, r in enumerate(c, 1):
        check((r["op"], r["phase"]) == (op, phase), "C event order")
        idx = r["tact"] - 1
        check(
            r["pc"] == 0o100 + len(case["program"]) - 1 and r["command"] >> 12 == op,
            "instruction",
        )
        pulse = schedule(op, phase)
        events.extend(pulse)
        if op == 7:
            rtl = steps(
                stream,
                7,
                phase,
                {1: [0], 2: range(1, 19), 3: range(1, 19), 4: range(1, 37)}[phase],
            )
            if phase in (2, 3):
                check([v[3] for v in rtl] == r["remainders"], "division recurrence")
                for event in pulse:
                    if event["event"] == "remainder":
                        j = event["step"] - 1
                        event.update(
                            s=r["remainders"][j],
                            quotient=r["digits"][j],
                            rtl_s=rtl[j][3],
                        )
            if phase == 4:
                for event in pulse:
                    if event["event"] == "transfer" and event["step"] < 36:
                        event["rtl_s"] = rtl[event["step"] - 1][3]
            x, y = int(case["program"][0][1], 8), r["operand"]
            equal = x % U == y % U
            early = int(x % U > y % U or (equal and x >= U))
            phi = [early, early, early ^ int(equal and y < U), int(x % U >= y % U)][
                phase - 1
            ]
            check(
                r["phi"] == phi and em[idx]["phi"] == (phi if phase == 4 else 0),
                "division phi",
            )
        else:
            rtl = steps(stream, op, phase, range(37))
            words = [int(v, 8) for _, v in case["program"]]
            x, y = words[-2:]
            start = encoded(words[0]) if op == 5 else 0
            (wire,) = product_trace([(start, x, y)])
            ref = check_product(r, rtl, wire, start, x, y)
            both_zero = op == 6 and not (x % U or y % U)
            expected = ref["rounded"] >> 6
            parity = SIGN if (x ^ y) >= U else 0
            check(r["s"] == (parity if both_zero else expected), "C rounded S")
            alternate = ref["once"]
            if op == 6 and (not x % U or not y % U):
                alternate = parity
            if op == 5 and ref["raw"] == ACC and alternate == 0:
                alternate = SIGN
            check(
                em[idx]["s"] == alternate,
                f"external single-cut reading {em[idx]['s']} vs {alternate}",
            )
            for event in pulse:
                if event["event"] == "gate":
                    j = event["step"] - 1
                    event.update(
                        shifted=ref["shifted"][j],
                        selected=ref["selected"][j],
                        s43={
                            "C": r["partials"][j],
                            "RTL": 64 * rtl[j + 1][3] + rtl[j + 1][5],
                            "Rattle": wire[3 * j + 2],
                        },
                    )
                elif event["event"] == "negative-round":
                    event.update(
                        raw=ref["raw"],
                        guard=ref["raw"] & 63,
                        correction=min(0, r["correction"]),
                    )
            pulse[-1]["correction"] = max(0, r["correction"])
            pulse[-1]["alternatives"] = dict(
                exact=ref["exact"],
                single_cut=ref["once"],
                guarded=expected,
                external_expected=alternate,
            )
        summary = {
            k: {f: v[f] for f in ("s", "r", "extra", "omega", "phi") if f in v}
            for k, v in (
                ("C", r),
                ("Rattle", rat[idx]),
                ("EMURAL", em[idx]),
                ("RTL", dict(zip(("s", "r", "extra", "omega", "phi"), rtl[-1][3:8]))),
            )
        }
        for field in ("s", "extra", "omega", "phi"):
            check(
                summary["Rattle"][field] == summary["RTL"][field], f"RTL/Rattle {field}"
            )
            if op == 7 or not both_zero:
                check(summary["C"][field] == summary["RTL"][field], f"C/RTL {field}")
        if phase == len(c):
            check(all(v["r"] % U == 0 for v in summary.values()), "uncleared magnitude")
            if op == 7:
                check(summary["C"]["s"] == summary["EMURAL"]["s"], "division result")
            pulse[-1].update(
                reported_r=0, ambiguous_r=[k for k, v in summary.items() if v["r"]]
            )
        pulse[-1]["boundary"] = summary
    check(next(stream, None) is None, "extra RTL event")
    return dict(
        reading="product-zero"
        if case["id"] == "mac-zero" or (op == 6 and both_zero)
        else None,
        case=case,
        command=c[0]["command"],
        pc=c[0]["pc"],
        events=events,
        elapsed_ns=REV * len(c),
        c_trace=c,
    )


def seeded(count):
    rng = random.Random(SEED)
    splits = Counter()
    witnesses = []
    for base in range(0, count, 20):
        ops = []
        inputs = []
        programs = []
        for i in range(base, min(base + 20, count)):
            pos = len(ops)
            x = rng.randrange(1, U) + (i % 2) * U
            y = rng.randrange(1, U) + ((i >> 1) % 2) * U
            if i & 4:
                add = rng.randrange(1, U) + ((i >> 3) % 2) * U
                ops.extend([(2, add), (15, x), (5, y)])
                inputs.append((encoded(add), x, y))
            else:
                ops.extend([(2, x), (6, y)])
                inputs.append((0, x, y))
            programs.append(ops[pos:])
        case = arithmetic(f"batch-{base}", "T45", ops)
        c, stream, em, rat = capture(case)
        for j, (r, wire, args) in enumerate(
            zip(c, product_trace(inputs), inputs, strict=True)
        ):
            try:
                op = r["op"]
                idx = r["tact"] - 1
                rtl = steps(stream, op, 1, range(37))
                ref = check_product(r, rtl, wire, *args)
                check(
                    ref["rounded"]
                    == 64 * r["s"] + r["extra"]
                    == 64 * rat[idx]["s"] + rat[idx]["extra"],
                    "C/Rattle result",
                )
                check(
                    em[idx]["s"] == ref["once"],
                    f"EMURAL vs single cut {ref['once']} exact {ref['exact']}",
                )
                splits["once_vs_exact"] += int(ref["once"] != ref["exact"])
                splits[f"0{op}"] += int(r["s"] != em[idx]["s"])
                if len({ref["exact"], ref["once"], r["s"]}) > 1:
                    key = f"random-{base + j}"
                    record = dict(
                        case=arithmetic(key, "T45", programs[j]),
                        values=[r["s"], em[idx]["s"], ref["exact"]],
                    )
                    save(OUT / "seeded" / (key + ".json"), record)
                    witnesses.append(key)
            except ValueError as exc:
                raise ValueError(
                    f"seed {SEED} index {base + j} {args} {r['s']} {em[idx]['s']} {exc}"
                ) from exc
        check(next(stream, None) is None, "extra batch step")
    return dict(count=count, seed=SEED, differences=splits, witnesses=witnesses)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--extended", action="store_true")
    args = parser.parse_args()
    if args.replay:
        old = json.loads(args.replay.read_text())
        new = measure(old["case"])
        if "values" in old:
            last = new["events"][-1]
            check(
                [last["boundary"][n]["s"] for n in ("C", "EMURAL")]
                + [last["alternatives"]["exact"]]
                == old["values"],
                "seeded observations changed",
            )
            save(OUT / "replay" / (old["case"]["id"] + ".json"), new)
        else:
            check(new == old, "timing replay changed")
        print("reproduced", old["case"]["id"])
        return
    results = []
    for case in cases_for_timing():
        try:
            trace = measure(case)
        except Exception as exc:
            raise ValueError(case["id"]) from exc
        save(OUT / "replay" / (case["id"] + ".json"), trace)
        results.append(case["id"])
    data = dict(cases=results, seeded=seeded(10000 if args.extended else 80))
    save(OUT / "clock.json", clock())
    save(OUT / "summary.json", data)
    print(
        len(results),
        "timing replays",
        data["seeded"]["count"],
        data["seeded"]["differences"],
    )


if __name__ == "__main__":
    main()
