"""Directed checks on raw states, with book scans identified in README.md."""
import random
import subprocess
import sys


def run(*pairs):
    data = "".join(f"{op} {word}\n" for op, word in pairs)
    output = subprocess.check_output(["vvp", sys.argv[1]], input=data, text=True)
    return [tuple(map(int, row.split())) for row in output.splitlines()]


sign = 1 << 35
minus_zero = (1 << 37) - 1
half = sign >> 1
# T37, T39, T40, T45. S includes the sign pair.
assert run((2, sign + (sign - 1 - 0o057513053055)),
           (1, 0o757513053057))[-1] == (0o1077777777776, 0o757513053057, 63, 1, 1, 0)
assert run((2, 0o252005520055), (3, 0o151001250152))[-1] == (
    0o101004247703, 0o151001250152, 0, 0, 0, 0)
assert run((2, 0o450507705050), (4, 0o017170001010))[-1] == (
    0o031317704040, 0o017170001010, 0, 0, 0, 0)
assert run((0o17, 0o527000000032), (5, 0o250000000002))[-1] == (
    0o1706717777755, sign, 63, 1, 0, 0)
# T49-51. After bit five the remainder is +divisor and stays there.
p, d = 91 << 27, 7 << 31
assert run((2, p), (7, d)) == [
    (p, p, 0, 0, 0, 0),
    (minus_zero - (d-p), d, 63, 0, 0, 0),
    (d, d, 0, 0, 0, 0),
    (d, d, 0b011010, 0, 0, 0),
    (13 << 31, 0, 0, 0, 0, 0),
]
# Derived cases. Nearest integer quotient for both signs.
seventh = (sign + 3) // 7
assert run((2, 1), (7, 7))[-1] == (seventh, 0, 0, 0, 0, 0)
assert run((2, 1), (7, sign+7))[-1] == (minus_zero-seventh, sign, 63, 1, 0, 0)
assert run((2, 1), (6, half-1))[-1] == (0, 0, 0, 0, 0, 0)
assert run((2, 1), (6, half))[-1] == (1, 0, 0, 0, 0, 0)
assert run((2, 1), (6, sign+half))[-1] == (minus_zero-1, sign, 63, 1, 0, 0)
assert run((2, half), (0o26, half), (0o15, 0))[1:] == [
    (sign, half, 0, 0, 0, 0),
    (half, half, 0, 0, 0, 0),
    (1 << 18, 1 << 18, 0, 0, 0, half),
]
assert run((2, 1), (0o15, 0))[-1] == (
    minus_zero - (34 << 18), sign + (34 << 18), 63, 0, 0, half)
for zero in (0, sign):
    assert run((2, zero), (0o15, 0))[-1] == (minus_zero, sign, 63, 1, 0, zero)
assert run((2, 3), (3, 3), (1, 2))[1:] == [
    (minus_zero, sign+3, 63, 1, 0, 0),
    (2, 2, 0, 0, 0, 0),
]

# Exercise both divisor signs without using the non-restoring recurrence.
random_source = random.Random(4373)
instructions = []
expected = []
for i in range(1024):
    divisor = random_source.randrange(2, sign)
    dividend = random_source.randrange(1, divisor)
    negative = bool(i & 1) != bool(i & 2)
    instructions.extend([(2, dividend | (sign if i & 1 else 0)),
                         (7, divisor | (sign if i & 2 else 0))])
    rounded = (sign * dividend + divisor // 2) // divisor
    expected.append((minus_zero-rounded, sign, 63, 1, 0, 0) if negative
                    else (rounded, 0, 0, 0, 0, 0))
assert run(*instructions)[4::5] == expected
