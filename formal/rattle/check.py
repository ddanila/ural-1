"""Black-box checks on the proof build. See README for the TU2 edition."""

import struct
import subprocess
import sys


def run(*commands):
    data = b"".join(struct.pack("<QQ", *pair) for pair in commands)
    out = subprocess.check_output([sys.argv[1]], input=data)
    rows = list(struct.iter_unpack("<6Q", out))
    expected = sum({7: 4, 0o15: 2}.get(op, 1) for op, _ in commands)
    if len(rows) != expected:
        raise ValueError(f"{commands}: {len(rows)} tacts instead of {expected}")
    return rows


def check(actual, expected):
    if actual != expected:
        raise ValueError(f"received {actual}, expected {expected}")


unit = 1 << 35
minus_zero = (1 << 37) - 1
# TU2 pp. 47-48, table 8.3. 91/256 divided by 7/16.
d = 7 * unit // 16
rows = run((2, 91 * unit // 256), (7, d))
check(rows[1][0], minus_zero - 21 * unit // 256)
check(rows[3][0], d)
check(rows[3][2], 0b011010)
check(rows[4], (13 * unit // 16, 0, 0, 0, 0, 0))

# TU2 p. 43, table 8.2. Negative product after rounding.
row = run((0o17, 0o527000000032), (5, 0o250000000002))[-1]
check(row, (0o1706717777755, unit, 63, 1, 0, 0))

# Computed checks from TU2 pp. 32, 34, 37, 41-42, 46, 60-62 and 67.
check(run((2, 1), (7, 7))[-1][0], (unit + 3) // 7)
check(run((2, 4), (3, 4))[-1], (minus_zero, unit + 4, 63, 1, 0, 0))
check(run((2, unit + 5), (4, unit + 2))[-1], (3, 2, 0, 0, 0, 0))
check(run((2, unit - 1), (0o26, 1))[-1], (unit, 1, 0, 0, 0, 0))
check(run((2, unit), (0o15, 0))[-1], (minus_zero, unit, 63, 1, 0, unit))
for sign in [0, unit]:
    check(run((2, sign + unit - 1), (1, sign + 1))[-1][4], 1)
    # TU2 p. 61. At ±1 the magnitude has zero fractional bits and overflows.
    norm = run((2, sign + unit - 1), (1, sign + 1), (0o15, 0))
    check((norm[-2][3], norm[-1][3], norm[-1][5]), (0, 0, sign + unit // 2))
    for guard in (31, 32, 33):
        row = run((2, sign + guard), (6, unit // 64))[-1]
        magnitude = int(guard >= 32)
        check(row[0], minus_zero - magnitude if sign else magnitude)
        check(row[2], 63 if sign else 0)
print("Rattle arithmetic examples passed")
