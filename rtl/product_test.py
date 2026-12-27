"""Directed trace checks for the product and division observations."""

import subprocess
import sys
from collections import namedtuple

Row = namedtuple("Row", "op tact step s r extra omega phi low")
U = 1 << 35
NEG_ZERO = (1 << 37) - 1
HALF = U // 2


def run(*instructions):
    command = "".join(f"{op} {word}\n" for op, word in instructions)
    data = subprocess.check_output(["vvp", sys.argv[1]], text=True, input=command)
    rows = [Row(*map(int, line.split())) for line in data.splitlines()]
    op = instructions[-1][0]
    positions = (
        [(1, i) for i in range(37)]
        if op != 7
        else (
            [(1, 0)]
            + [
                (part, i + 1)
                for part in (2, 3, 4)
                for i in range(36 if part == 4 else 18)
            ]
        )
    )
    assert [(r.op, r.tact, r.step) for r in rows] == [(op, t, i) for t, i in positions]
    return rows


# T44 table 8.2 and T45 p.43. The sign occupies the first position.
factor = 0o127000000032
product = run((0o17, U + factor), (5, 0o250000000002))
for i, r in enumerate(product[:-1]):
    assert r.r >= U and (r.r - U) * 64 + r.low == (factor * 64) >> i
    assert (r.omega, r.phi) == (0, 0)
assert [i for i in range(1, 36) if product[i].extra != product[i - 1].extra] == [
    1,
    3,
    5,
    34,
]
assert product[35] == Row(5, 1, 35, 0o1706717777756, U, 0o20, 0, 0, 0o25)
assert product[36] == Row(5, 1, 36, 0o1706717777755, U, 0o77, 1, 0, 0)

# T42 and T139. The exact numerator exceeds half by two. With the
# multiplier 3, the shifted terms contribute 21 and 10 guard units.
for left, right in [(3, 5726623062), (5726623062, 3)]:
    assert left * right == HALF + 2
    small = run((2, left), (6, right))
    assert (small[35].s, small[35].extra) == (0, 31)
    assert small[36] == Row(6, 1, 36, 0, 0, 0, 0, 0, 0)

# Y213 p. 210. In 06 only a nonzero multiplier selects a transfer.
# The trigger holds the product sign until the last step, then follows S.
for a in (0, U):
    for b in (0, U):
        trigger = a ^ b
        right_zero = run((2, a + HALF), (6, b))
        assert all(row.r & U == trigger for row in right_zero[:-1])
        assert right_zero[-1] == Row(6, 1, 36, 0, 0, 0, 0, 0, 0)
        left_zero = run((2, a), (6, b + HALF))
        assert left_zero[-1] == Row(
            6,
            1,
            36,
            NEG_ZERO if trigger else 0,
            trigger,
            63 if trigger else 0,
            int(bool(trigger)),
            0,
            0,
        )

# First nonzero fraction bit followed by 34 unselected transfers. T42–43.
for sign in (0, U):
    tie = run((2, sign + 1), (6, HALF))
    assert all(r.extra == (31 if sign else 32) for r in tie[1:36])
    assert tie[-1].s == (NEG_ZERO - 1 if sign else 1)
    assert tie[-1].extra == (63 if sign else 0)
    assert tie[-1].phi == 0
# Last multiplier bit, exact cancellation and MAC overflow.
last = run((2, HALF), (6, 1))
assert all(row.s == row.extra == 0 for row in last[:35])
assert last[35].extra == 32 and last[36].s == 1
cancel = run((2, HALF // 2), (0o17, U + HALF), (5, HALF))
assert cancel[-1].s == NEG_ZERO and cancel[-1].extra == 63
overflow = run((2, U - 1), (0o17, HALF), (5, HALF))
assert overflow[-1].s == U - 1 + HALF // 2 and overflow[-1].phi == 1

# 05 takes the extra places of R as they stand. 3 shifted right by one place
# leaves 1.5 units. The product by one half is 0.75. 06 and 17 clear them.
CONST, SHIFT = 16, 9
shifted = (CONST, 0o4001), (0o17, 3), (SHIFT, 0)
kept = run(*shifted, (5, HALF))
assert [(r.r, r.low) for r in kept[:3]] == [(1, 32), (0, 48), (0, 24)]
assert (kept[1].s, kept[1].extra) == (2, 16) and kept[-1].s == 2
for clearing in ([(6, HALF)], [(0o17, 1), (5, HALF)]):
    rows = run(*shifted, *clearing)
    assert [(r.r, r.low) for r in rows[:2]] == [(1, 0), (0, 32)]

# Division signs and timings from T142–151. Only inspect the R magnitude
# during transfer. The trigger remains separate from the cleared register.
ordinary = run((2, 91 << 27), (7, 7 << 31))
assert ordinary[-1].s == 13 << 31 and not any(r.phi for r in ordinary)
for x, y, pre, post in [
    (HALF, HALF, 0, 1),
    (HALF + U, HALF, 1, 0),
    (HALF, HALF + U, 0, 0),
    (HALF + U, HALF + U, 1, 1),
    (HALF + 1, HALF, 1, 1),
    (HALF - 1, HALF, 0, 0),
]:
    rows = run((2, x), (7, y))
    assert all(r.phi == pre for r in rows[:36])
    assert all(r.phi == post for r in rows[36:-1])
    assert rows[-1].phi == int(x % U >= y % U)
    assert all(r.r == y for r in rows[:37])
    assert all(r.r % U == 0 for r in rows[37:])
print("RTL multiplication and division event tests passed")
