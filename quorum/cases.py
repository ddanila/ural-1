"""Generate a common image and a straight-line arithmetic projection."""

import json
import random
from pathlib import Path

U = 1 << 35
SIGN = (U << 2) - 1
ARITH = (1, 2, 3, 4, 5, 6, 7, 0o15, 0o26)
AUX = 0o17
SEED = 1958
DURATION = {7: 4, 0o15: 2}
WIDTH = {
    "s": 37,
    "r": 36,
    "extra": 6,
    "omega": 1,
    "phi": 1,
    "pc": 11,
    "command": 18,
    "f": 12,
}


def check(ok, why):
    if not ok:
        raise ValueError(why)


def octal(n, bits):
    check(type(n) is int and 0 <= n < 1 << bits, f"{n!r} outside {bits} bits")
    return f"{n:0{(bits + 2) // 3}o}"


def number(s, bits):
    n = int(s, 8)
    check(s == octal(n, bits), f"noncanonical octal {s}")
    return n


def durations(case):
    return sum(DURATION.get(int(o, 8), 1) for o, x in case["program"])


def arithmetic(name, source, ops, expected=None, reading=None):
    rows = [[octal(op, 5), octal(x, 36)] for op, x in ops]
    return {
        "id": name,
        "source": source,
        "program": rows,
        "expected": expected or {},
        "reading": reading,
    }


def cpu(
    name,
    source,
    code,
    data=None,
    start=0o100,
    limit=32,
    mode="normal",
    expected=None,
    reading=None,
):
    image = {
        octal((start + i) % 2048, 11): octal(cmd, 18) for i, cmd in enumerate(code)
    }
    for addr, x in (data or {}).items():
        pos = octal(addr, 11)
        check(pos not in image, "duplicate address")
        image[pos] = octal(x, 18)
    return {
        "id": name,
        "source": source,
        "image": image,
        "entry": octal(start, 11),
        "limit": limit,
        "mode": mode,
        "expected": expected or {},
        "reading": reading,
    }


def project(case):
    if "program" not in case:
        return case
    check(
        not {"image", "entry", "limit", "mode"}.intersection(case),
        "mixed image and program",
    )
    ops = case["program"]
    check(0 < len(ops) <= 64, "bad arithmetic length")
    code = []
    data = {}
    for i, (op, x) in enumerate(ops):
        op = number(op, 5)
        check(op in (*ARITH, AUX), "not arithmetic")
        operand = number(x, 36)
        check(op != 0o15 or operand == 0, "normalization destination must start clear")
        addr = 0o400 + 2 * i
        code.append((op << 12) + 0o4000 + addr)
        data[addr], data[addr + 1] = divmod(operand, 1 << 18)
    return cpu(
        case["id"], case["source"], code, data, limit=durations(case), mode="block"
    )


def validate(case):
    import re

    check(re.fullmatch(r"[a-z0-9-]+", case["id"]), "unsafe case name")
    check(case["source"] and isinstance(case["expected"], dict), "missing evidence")
    check(
        (case["source"] == "open") == bool(case.get("reading")),
        "inconsistent open reading",
    )
    c = project(case)
    number(c["entry"], 11)
    check(type(c["limit"]) is int and 0 < c["limit"] <= 4096, "tact limit")
    check(c["mode"] in ("normal", "block", "stop"), "switches")
    for a, w in c["image"].items():
        number(a, 11)
        number(w, 18)
    for k, v in case["expected"].items():
        if k in ("omega", "phi"):
            octal(v, 1)
        elif k == "stop":
            check(v in ("halt", "overflow"), "bad stop")
        else:
            number(v, WIDTH[k])
    return c


def quotient(x, y):
    # Exact rational oracle for proper positive fractions, including bit 36.
    q, r = divmod(x * U, y)
    return octal(q + int(2 * r >= y), 37)


def arithmetic_cases(count):
    yield from json.loads(Path("evidence/manual.json").read_text())
    yield from json.loads(Path("evidence/conversions.json").read_text())
    for name, value in (("plus", 0), ("minus", U)):
        yield arithmetic(
            name + "-zero",
            "T34",
            [(2, value)],
            {"s": octal(SIGN if value else 0, 37), "omega": int(bool(value))},
        )
    yield arithmetic(
        "positive-overflow",
        "T35",
        [(2, U - 1), (1, 1)],
        {"s": octal(U, 37), "phi": 1, "omega": 0},
    )
    yield arithmetic("cancel", "T35", [(2, 7), (3, 7)], {"s": octal(SIGN, 37)})
    yield arithmetic(
        "hidden-carry",
        "T35",
        [(2, U - 1)] + [(1, U - 1)] * 4 + [(3, U - 4)],
        {"s": octal(SIGN, 37), "extra": "00"},
    )
    yield arithmetic(
        "checksum-carry",
        "T70",
        [(2, U - 1)] + [(0o26, U - 1)] * 4 + [(0o26, 2 * U - 4)],
        {"s": octal(SIGN, 37), "extra": "00", "phi": 0},
    )
    for name, x, y in (
        ("one-seventh", 1, 7),
        ("round-down", 1, 3),
        ("round-up", 2, 3),
        ("below-unit", U - 2, U - 1),
    ):
        yield arithmetic(name, "T50", [(2, x), (7, y)], {"s": quotient(x, y)})
    for name, x in (
        ("left", 5),
        ("negative", U + 17),
        ("normal", U // 2),
        ("pluszero", 0),
        ("minuszero", U),
    ):
        yield arithmetic("norm-" + name, "T65", [(2, x), (0o15, 0)])
    yield arithmetic("norm-excess", "T65", [(2, U - 1), (1, 1), (0o15, 0)])
    for name, ops, reading in (
        ("div-zero", [(2, 1), (7, 0)], "division-zero"),
        ("zero-zero", [(2, 0), (7, 0)], "division-zero"),
        ("mul-zero", [(2, U + 3), (6, 0)], "product-zero"),
        ("mac-zero", [(2, 0), (AUX, U), (5, 3)], "product-zero"),
    ):
        yield arithmetic(name, "open", ops, reading=reading)
    for suffix, sign in (("plus", 0), ("minus", U)):
        for idx, x in enumerate((U // 2 - 1, U // 2, U // 2 + 1)):
            # One significant multiplier bit isolates the guard decision.
            magnitude = int(x >= U // 2)
            result = SIGN - magnitude if sign else magnitude
            yield arithmetic(
                f"guard-{suffix}-{idx}",
                "T45",
                [(2, x + sign), (6, 1)],
                {"s": octal(result, 37)},
            )
    yield arithmetic(
        "subtract-overflow",
        "T39",
        [(2, U - 1), (3, U + 1)],
        {"phi": 1, "s": octal(U, 37)},
    )
    yield arithmetic("norm-negative-excess", "T65", [(2, 2 * U - 1), (3, 1), (0o15, 0)])
    rng = random.Random(SEED)
    for i in range(count):
        x = rng.randrange(1, U)
        y = rng.randrange(1, U)
        sx = U if i & 1 else 0
        sy = U if i & 2 else 0
        for op, ref in [
            (1, "T35"),
            (2, "T34"),
            (3, "T39"),
            (4, "T40"),
            (5, "T45"),
            (6, "T45"),
            (7, "T50"),
            (0o15, "T65"),
            (0o26, "T70"),
        ]:
            ops = [(2, x + sx), (op, y + sy)]
            expected = {}
            if op == 7:
                lo, hi = sorted((x, y))
                ops = [(2, lo + sx), (7, hi + sy)]
                q = int(quotient(lo, hi), 8)
                expected = {"s": octal(SIGN - q if sx != sy else q, 37)}
            elif op == 5:
                ops.insert(1, (AUX, y + sx))
            elif op == 2:
                ops = ops[1:]
            elif op == 0o15:
                ops[-1] = (op, 0)
            yield arithmetic(f"seed-{SEED}-{i}-{op:02o}", ref, ops, expected)


def controls():
    halt = 0o370000
    yield cpu(
        "idle",
        "K33",
        [i << 12 for i in (0, 0o27, 0o33, 0o35, 0o36)] + [halt],
        expected={"pc": "0106", "stop": "halt"},
    )
    yield cpu("wrap", "M120", [0o200003, halt], start=0o3777, expected={"pc": "0001"})
    yield cpu(
        "odd-store",
        "K28",
        [0o200005, 0o160201, 0o020201, 0o320000, 0o340000, halt],
        {0o200: 0o777777},
    )
    yield cpu(
        "full-store",
        "K28",
        [0o024200, 0o164202, 0o174202, 0o374202],
        {0o200: 0o123456, 0o201: 0o654321},
        expected={"r": "123456654321"},
    )
    yield cpu(
        "self-modify",
        "K28",
        [0o020200, 0o160102, 0o220102],
        {0o200: halt},
        expected={"pc": "0103", "stop": "halt"},
    )
    yield cpu(
        "branches",
        "K29",
        [0o200001, 0o210104, 0o204001, 0o210105, 0o220104, 0o220107, 0o220106, halt],
        expected={"pc": "0110"},
    )
    yield cpu("key-off", "K30", [0o230006, halt, halt], expected={"pc": "0102"})
    yield cpu("indexed-loop", "K30", [0o250002, 0o600004, 0o240101, halt])
    yield cpu(
        "stride-two",
        "K30",
        [0o254004, 0o424204, 0o240101, halt],
        {0o200: 1, 0o202: 2, 0o204: 3},
    )
    yield cpu(
        "modify",
        "K32",
        [0o300200, 0o200001, 0o300201, 0o200002, halt],
        {0o200: 2, 0o201: 0o400001},
    )
    yield cpu(
        "modifier-chain",
        "K32",
        [0o300200, 0o300200, 0o200002, halt],
        {0o200: 1, 0o201: 2},
    )
    yield cpu(
        "logic",
        "K26",
        [0o024200, 0o104202, 0o124204, 0o134206, 0o144200, 0o140201, halt],
        {0o200: 0o123456, 0o201: 0o654321, 0o202: 0o400000, 0o204: 0o177777, 0o206: 1},
    )
    yield cpu(
        "shift",
        "K26",
        [0o200003, 0o174200, 0o110000, 0o204002, 0o174200, 0o110000, halt],
        {0o200: 0o1234, 0o201: 0o77},
    )
    yield cpu(
        "overflow-stop",
        "Z7",
        [0o024200, 0o014200, 0, halt],
        {0o200: 0o300000},
        mode="stop",
        expected={"pc": "0103", "stop": "overflow"},
    )
    yield cpu(
        "division-loop",
        "T50",
        [0o250001, 0o024200, 0o074202, 0o240101, halt],
        {0o200: 0o133000, 0o202: 0o160000},
    )
    yield cpu(
        "overflow-skip",
        "Z7",
        [0o024200, 0o014200, 0o220102, halt],
        {0o200: 0o300000},
        expected={"pc": "0104", "stop": "halt"},
    )
    yield cpu(
        "even-store", "K28", [0o200017, 0o160200, 0o024200, halt], {0o201: 0o123456}
    )
    yield cpu("loop-carry", "K30", [0o250002, 0o614001, 0o240101, halt])
    yield cpu(
        "indexed-opcode",
        "K30",
        [0o250002, 0o620001, 0o240101, halt],
        {0: halt},
        expected={"pc": "0001", "f": "7776"},
    )
    yield cpu(
        "odd-full",
        "open",
        [0o024201, 0o164203, halt],
        {0o200: 1, 0o201: 2},
        reading="odd-full",
    )
