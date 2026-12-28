"""Generate a common image and a straight-line arithmetic projection."""

import csv
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ural

U = 1 << 35
SIGN = (U << 2) - 1
ARITH = (1, 2, 3, 4, 5, 6, 7, 0o15, 0o26)
AUX = 0o17
LOGIC = (0o10, 0o11, 0o12, 0o13, 0o14, 0o20)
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

OPEN = {
    r["id"]: r
    for r in csv.DictReader(
        Path("reference/discrepancies.csv").read_text().splitlines()
    )
    if r["status"] == "open"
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
        check(op in (*ARITH, AUX, *LOGIC), "not arithmetic")
        operand = number(x, 36)
        check(op != 0o15 or operand == 0, "normalization destination must start clear")
        if op in (0o11, 0o20):
            # No operand cell. 20 carries its constant in the command.
            check(operand < (1 << 12 if op == 0o20 else 1), "constant too long")
            code.append((op << 12) + operand)
            continue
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
    check(not case.get("reading") or case["reading"] in OPEN, "unknown reading")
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
        elif k == "printed":
            number(v, 36)
        elif k == "stop":
            check(v in ("halt", "overflow", "none"), "bad stop")
        else:
            number(v, WIDTH[k])
    return c


def quotient(x, y):
    # Exact rational oracle for proper positive fractions, including bit 36.
    q, r = divmod(x * U, y)
    return octal(q + int(2 * r >= y), 37)


def signed(word):
    return U - word if word >= U else word


def completed(value, overflow=False):
    """Final S and flags for an exact nonzero result in units of 2^-35."""
    return {
        "s": octal(SIGN + value if value < 0 else value, 37),
        "omega": int(value < 0),
        "phi": int(overflow and abs(value) >= U),
    }


def products(addend, x, y):
    """Final values with one exact rounding and with six guard places."""
    m, n = abs(x), abs(y)
    sign = 1 if (x < 0) == (y < 0) else -1
    parts = sum((m << (i + 6)) >> 35 for i in range(35) if n >> i & 1)
    out = []
    for total, unit in ((addend * U + sign * m * n, U), (addend * 64 + sign * parts, 64)):
        size = (2 * abs(total) + unit) // (2 * unit)
        out.append(size if total > 0 else -size)
    return out


def seeded(op, x, y):
    """Integer result of one seeded operation, and the open reading if any.

    x is the loaded word and, with the sign, the multiplicand of 05.
    """
    a, b = signed(x), signed(y)
    if op in (5, 6):
        factor = signed((y % U) + (x & U)) if op == 5 else a
        _, guarded = products(a if op == 5 else 0, factor, b)
        return completed(guarded, op == 5), None
    if op == 0o15:
        # T65. Left shifts return a negative count at position 19.
        shifts = 35 - abs(a).bit_length()
        return {"s": octal(SIGN - (shifts << 18), 37)}, None
    value = {1: a + b, 0o26: a + b, 2: b, 3: a - b, 4: abs(a) - abs(b)}[op]
    return completed(value, op in (1, 3)), None


def zeros():
    """The tables in evidence/signs-and-odd-addresses.md, worked by hand."""
    names = {0: "p", U: "m"}
    third = U // 2 + 3
    for a in (0, U):
        for b in (0, U):
            minus = a != b
            signs = names[a] + names[b]
            # Multiplier zero, both zero, then multiplicand zero.
            for kind, x, y, result in (
                ("rhs", 3, 0, 0),
                ("both", 0, 0, 0),
                ("lhs", 0, third, SIGN if minus else 0),
            ):
                yield arithmetic(
                    f"mul-{kind}-zero-{signs}",
                    "Y213",
                    [(2, x + a), (6, y + b)],
                    {"s": octal(result, 37), "extra": octal(result & 63, 6)}
                    | {"omega": int(bool(result)), "phi": 0},
                )
                for start in (0, U):
                    left = SIGN if start or result else 0
                    yield arithmetic(
                        f"mac-{kind}-zero-{names[start]}{signs}",
                        "T139",
                        [(2, start), (AUX, x + a), (5, y + b)],
                        {"s": octal(left, 37), "omega": int(bool(left)), "phi": 0},
                    )
            yield arithmetic(
                f"div-lhs-zero-{signs}",
                "Y214",
                [(2, a), (7, third + b)],
                {"s": octal(0, 37), "omega": 0, "phi": 0},
            )
            yield arithmetic(
                f"div-both-zero-{signs}",
                "Y214",
                [(2, a), (7, b)],
                {"s": octal(0 if minus else 2 * U - 1, 37)}
                | {"omega": int(not minus), "phi": 1},
            )
            for n in (1, 2, third, U - 1):
                even = n + n % 2
                negative = minus and even < U
                s = 2 * U + even - 1 if negative else 2 * U - even
                yield arithmetic(
                    f"div-rhs-zero-{n:o}-{signs}",
                    "T142",
                    [(2, n + a), (7, b)],
                    {"s": octal(s, 37), "omega": int(negative), "phi": 1},
                )
            # Beyond the overflow digit the order of shift and comparison shows.
            yield arithmetic(
                f"div-far-above-{signs}", "T147", [(2, third + a), (7, 5 + b)]
            )
    # 0 / 0 leaves the trigger at one while the sign of S is zero.
    quotient_zero = [(2, 0), (7, 0)]
    yield arithmetic(
        "trigger-04",
        "T105",
        [*quotient_zero, (4, U // 2)],
        {"s": octal(SIGN - U // 2, 37), "omega": 1, "phi": 0},
    )
    yield arithmetic(
        "trigger-06",
        "T105",
        [*quotient_zero, (6, U // 2)],
        {"s": octal(SIGN, 37), "omega": 1, "phi": 0},
    )
    yield arithmetic(
        "trigger-15",
        "T105",
        [*quotient_zero, (0o15, 0)],
        {"s": octal(1 << 18, 37), "omega": 0, "phi": 0},
    )
    # 17 with the other sign. S is then read with its digits inverted.
    yield arithmetic(
        "trigger-17-04",
        "T105",
        [(2, 5), (AUX, U + 1), (4, 0)],
        {"s": octal(U - 1 - 5, 37), "omega": 0},
    )
    half = U // 2  # minus (all ones less 5) times one half, rounded
    yield arithmetic(
        "trigger-17-06",
        "T105",
        [(2, 5), (AUX, U + 1), (6, half)],
        {"s": octal(SIGN - (U - 1 - 5) // 2, 37), "omega": 1},
    )
    yield arithmetic(
        "trigger-17-15",
        "T105",
        [(2, 3 * U // 4), (AUX, U + 1), (0o15, 0)],
        {"s": octal(SIGN - (2 << 18), 37), "omega": 0},
    )
    # R holds zero, so the count is cleared, but S still rotates.
    for name, x, r in (("plus", U - 1, U + 1), ("minus", 2 * U - 1, 1)):
        yield arithmetic(
            "trigger-17-15-" + name,
            "T105",
            [(2, x), (AUX, r), (0o15, 0)],
            {"s": octal(SIGN, 37), "omega": 1},
        )


def film():
    """The six divisions of the filmed test, and one pass of its loop.

    The quotients come from exact fractions, not from the film or a model.
    """
    start, mem = ural.assemble(Path("examples/film/division-test.asm").read_text())[:2]
    image = {octal(a, 11): octal(v, 18) for a, v in mem.items()}

    def word(addr):
        return (mem[addr] << 18) + mem[addr + 1]

    for i in range(6):
        x, y, stored = (word(0o300 + 6 * i + k) for k in (0, 2, 4))
        q, r = divmod(x % U * U, y % U)
        q += 2 * r >= y % U
        check((x ^ y) < U and stored == q % U, "film quotient")
        yield arithmetic(
            f"film-division-{i + 1}",
            "FILM",
            [(2, x), (7, y)],
            {"s": octal(q, 37), "omega": 0, "phi": int(q >= U)},
        )
    yield {
        "id": "film-loop",
        "source": "FILM",
        "image": image,
        "entry": octal(start, 11),
        "limit": 50,
        "mode": "block",
        "expected": {"pc": octal(start, 11), "phi": 0, "stop": "none"},
        "reading": None,
    }


def worked():
    """Printed examples, and the extra places worked by hand from the rules."""
    return json.loads(Path("evidence/worked.json").read_text())


def logic(op, x, y, n, constant):
    """Final state of 10-14 and 20 from the rules, without the models."""
    extra = 0
    if op == 0o10:
        word = x % U + (y & U)
    elif op == 0o11:
        word, extra = divmod((y << 6) >> n, 64) if n > 0 else ((y << -n) % (2 * U), 0)
    elif op == 0o20:
        word = (constant >> 11) * U + (constant % 2048 << 18)
    else:
        word = {0o12: x & y, 0o13: x | y, 0o14: x ^ y}[op]
    negative = word >= U
    if op in (0o10, 0o20):
        omega = negative
    elif op == 0o11:
        omega = word % U == 0
    else:
        omega = (word == 0) != (op == 0o14)
    return {
        "s": octal(SIGN - word % U if negative else word, 37),
        "r": octal(word, 36),
        "extra": octal(63 - extra if negative else extra, 6),
        "omega": int(omega),
        "phi": 0,
    }


def logic_cases(count):
    rng = random.Random(SEED + 1)
    for i in range(count):
        x, y = rng.randrange(2 * U), rng.randrange(2 * U)
        n = rng.randrange(1, 36) * (-1 if i & 1 else 1)
        constant = rng.randrange(1 << 12)
        for op, source in (
            (0o10, "K26"),
            (0o11, "T97"),
            (0o12, "T59"),
            (0o13, "T61"),
            (0o14, "T62"),
            (0o20, "M129"),
        ):
            ops = [(2, x), (op, y)]
            if op == 0o11:
                ops = [(0o20, abs(n) + (2048 if n > 0 else 0)), (AUX, y), (op, 0)]
            elif op == 0o20:
                ops = [(op, constant)]
            yield arithmetic(
                f"seed-{SEED}-{i}-{op:02o}",
                source,
                ops,
                logic(op, x, y, n, constant),
            )


def arithmetic_cases(count):
    yield from json.loads(Path("evidence/manual.json").read_text())
    yield from json.loads(Path("evidence/conversions.json").read_text())
    yield from (c for c in worked() if "program" in c)
    yield from (c for c in film() if "program" in c)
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
        expected = seeded(0o15, x, 0)[0] if x % U else None
        yield arithmetic("norm-" + name, "T65", [(2, x), (0o15, 0)], expected)
    yield arithmetic("norm-excess", "T65", [(2, U - 1), (1, 1), (0o15, 0)])
    yield from zeros()
    yield arithmetic("mul-zero", "Y213", [(2, U + 3), (6, 0)],
                     {"s": octal(0,37), "extra":"00", "omega":0})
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
    half = U // 2
    for name, x, y in (
        ("equal", half, half),
        ("equal-negative-divisor", half, half + U),
        ("equal-negative-dividend", half + U, half),
        ("equal-negative", half + U, half + U),
        ("above", half + half // 2, half),
        ("above-negative-dividend", half + half // 2 + U, half),
        ("above-negative-divisor", half + half // 2, half + U),
    ):
        yield arithmetic(
            "div-" + name, "T142", [(2, x), (7, y)], {"phi": 1}
        )
    yield from logic_cases(count)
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
            reading = None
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
            if op != 7:
                expected, reading = seeded(op, x + sx, y + sy)
            yield arithmetic(
                f"seed-{SEED}-{i}-{op:02o}",
                "open" if reading else ref,
                ops,
                expected,
                reading,
            )


def controls():
    halt = 0o370000
    yield from (c for c in worked() if "program" not in c)
    yield from (c for c in film() if "program" not in c)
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
    # Fig. 12.28 (B436). The C trace must show one repeated fetch, then none.
    yield cpu(
        "store-near",
        "B323",
        [0o200017, 0o160111, halt],
        start=0o76,
        expected={"pc": "0101", "stop": "halt"},
    )
    yield cpu(
        "store-far",
        "B323",
        [0o200017, 0o160200, halt],
        start=0o77,
        expected={"pc": "0102", "stop": "halt"},
    )
    # Distances 27 and 28, then −491 and −490.
    yield cpu(
        "store-limits",
        "B323",
        [0o200017, 0o160170, 0o160172, halt],
        expected={"pc": "0104", "stop": "halt"},
    )
    yield cpu(
        "store-limits-wrap",
        "B323",
        [0o200017, 0o160050, 0o160052, halt],
        start=0o1774,
        expected={"pc": "2000", "stop": "halt"},
    )
    yield cpu("loop-carry", "K30", [0o250002, 0o614001, 0o240101, halt])
    yield cpu(
        "indexed-opcode",
        "K30",
        [0o250002, 0o620001, 0o240101, halt],
        {0: halt},
        expected={"pc": "0001", "f": "7776"},
    )
    # Agreement only. No book result has been checked for these six.
    yield cpu(
        "logic-sign-only",
        "K26",
        [0o024200, 0o124202, halt],
        {0o200: 0o400000, 0o202: 0o400000},
    )
    for name, count, data in (
        ("long", 0o200043, {0o201: 7}),
        ("into-sign", 0o200001, {0o200: 0o200000}),
        ("negative-zero", 0o204000, {0o200: 0o400000}),
    ):
        yield cpu("shift-" + name, "K26", [count, 0o174200, 0o110000, halt], data)
    yield cpu("index-inactive", "K30", [0o600010, halt])
    yield cpu(
        "skip-over-wrap",
        "Z7",
        [0o024200, 0o014200],
        {0o200: 0o300000, 1: halt},
        start=0o3776,
    )
    yield cpu(
        "skip-onto-wrap",
        "Z7",
        [0o024200, 0o014200],
        {0o200: 0o300000, 0: halt},
        start=0o3775,
        expected={"pc": "0001"},
    )
    # An odd full address reads and writes the odd half alone.
    word = {0o200: 0o123456, 0o201: 0o234567, 0o202: 0o345670}
    for name, code, s in (
        ("load", [0o374201], 0o234567000000),
        ("and", [0o024200, 0o124201, 0o164300, 0o374300], 0o234567),
        ("store", [0o024200, 0o164203, 0o374202], 0o345670234567),
        ("norm", [0o024200, 0o154203, 0o374202], 0o345670471356),
    ):
        yield cpu("odd-full-" + name, "B244", code, word, expected={"s": octal(s, 37)})
    # Digits follow the trigger and the sign is А3. 0400 holds zero.
    data = {0o210: 0o300000, 0o213: 5, 0o214: 0o400000, 0o215: 1}
    data |= {0o216: 0o777777, 0o217: 0o777777}
    quotient_zero = [0o024400, 0o074400]
    overflow = [0o024210, 0o014210]
    for name, code, stored in (
        ("quotient", quotient_zero, U),
        ("overflow", overflow, U + U // 2),
        ("load-r", [0o024212, 0o174214], U - 1 - 5),
        ("sign", [*quotient_zero, 0o104400], U - 1),
        ("and", [*quotient_zero, 0o124216], U),
    ):
        yield cpu(
            "trigger-store-" + name,
            "A328",
            [*code, 0o320000, 0o164300, 0o374300],
            data,
            mode="block",
            expected={"s": octal(SIGN + U - stored if stored >= U else stored, 37)}
            | {"printed": octal(stored, 36)},
        )
