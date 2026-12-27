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

# Signs, zeros and stores, evidence/signs-and-odd-addresses.md.
ones = unit - 1
zeros = (0, unit)
for s in zeros:
    for d in zeros:
        # 0 / 0
        row = run((2, s), (7, d))[-1]
        check(row, (2 * unit - 1, unit, 63, 1, 1, 0) if s == d else (0, 0, 0, 0, 1, 0))
        check(run((2, s), (7, d + 5))[-1], (0,) * 6)
        # Two zero factors, then one.
        check(run((2, s), (6, d))[-1], (0,) * 6)
        check(run((2, s + 5), (6, d))[-1], (0,) * 6)
        negative = (minus_zero, unit, 63, 1, 0, 0)
        check(run((2, s), (6, d + 5))[-1], (0,) * 6 if s == d else negative)
        for q in (0, 5):
            for start in (0, unit, 9, unit + 9):
                row = run((2, start), (0o17, s), (5, d + q))[-1]
                minus = start >= unit or (q and s != d and start == 0)
                magnitude = start % unit
                check(row, (minus_zero - magnitude, unit, 63, 1, 0, 0)
                      if minus else (magnitude, 0, 0, 0, 0, 0))
        # n / 0
        for n in (1, 2, 3, 4, 5, 6, unit // 2, ones - 2, ones - 1, ones):
            even = n + n % 2
            row = run((2, s + n), (7, d))[-1]
            if s == d or even == unit:
                check(row, (2 * unit - even, 0, 0, 0, 1, 0))
            else:
                check(row, (2 * unit + even - 1, unit, 63, 1, 1, 0))

# The trigger differs from the sign of S after 17 and equal 0 / 0.
for n, stored in [
    (ones, 0o700000000000),
    (ones - 1, 0o740000000000),
    (0, ones),
    (1, ones - 1),
    # One rotation moves a digit into the overflow place.
    (unit // 2 + 5, unit + ones - 10),
]:
    for s in zeros:
        rows = run((2, s + n), (0o17, unit - s), (0o15, 0))
        check(rows[-1][5], stored ^ s)
        check((rows[-1][3], rows[-2][3]), (int(n == ones),) * 2)
        check(run((2, s + n), (0o17, unit - s), (4, 0))[-1][0], ones - n or minus_zero)
        row = run((2, s + n), (0o17, unit - s), (6, unit // 2))[-1]
        half = (ones - n + 1) // 2
        # The trigger gives the sign, also to a zero multiplicand.
        check(row[0], half if s else minus_zero - half)
rows = run((2, ones), (0o17, unit), (0o15, 0))
check(rows[-1][:5], (minus_zero, unit, 63, 1, 0))
equal = ((2, 0), (7, 0))
rows = run(*equal, (0o15, 0))
check(rows[-1], ((1 << 18), 1 << 18, 0, 0, 0, unit + unit // 2))
check(run(*equal, (4, 0))[-1][0], minus_zero)
check(run(*equal, (6, 0))[-1], (0,) * 6)
check(run(*equal, (6, 5))[-1], (minus_zero, unit, 63, 1, 0, 0))
for d in zeros:
    check(run(*equal, (5, d))[-1], (2 * unit, 0, 0, 0, 1, 0))

# Printed examples of TU2, cited by scan and printed page.
# T53 p. 50. The printed result complements the wrong number.
row = run((2, 0o235353740152), (0o10, 0o571725255356))[-1]
check(row, (0o1542424037625, 0o635353740152, 63, 1, 0, 0))
# T56 p. 53, T57 p. 54. Each printed result repeats one group of digits.
row = run((0o20, 0o0013), (0o17, 0o666515171577), (0o11, 0))[-1]
check(row, (0o1713031003777, 0o464746774000, 63, 0, 0, 0))
row = run((0o20, 0o4013), (0o17, 0o266515171577), (0o11, 0))[-1]
check(row, (0o0000055523236, 0o000055523236, 0o33, 0, 0, 0))
# T59 p. 56, T61 p. 58, T62 p. 59.
row = run((2, 0o644222444223), (0o12, 0o007770007770))[-1]
check(row, (0o4220004220, 0o004220004220, 0, 0, 0, 0))
row = run((2, 0o152000552000), (0o13, 0o407770007770))[-1]
check(row, (0o1620007220007, 0o557770557770, 63, 0, 0, 0))
row = run((2, 0o314770077005), (0o14, 0o252007777000))[-1]
check(row, (0o146777700005, 0o146777700005, 0, 1, 0, 0))
# T66 p. 63, T67 p. 64.
rows = run((2, unit + ones), (3, 0o223000000000), (0o15, 0))
check(rows[1][:3], (0o1155000000000, 0o623000000000, 63))
check(rows[2], (0o1466400000000, 0o711377777777, 0o37, 0, 0, 0))
check(rows[3], (0o0000001000000, 0o000001000000, 0, 0, 0, 0o711377777777))
rows = run((2, 0o6300), (0o15, 0))
check(rows[1][0], 0o314000000000)
check(rows[2], (0o1777750777777, 0o400027000000, 63, 0, 0, 0o314000000000))

# Extra places, evidence/extra-places.md.
half = [(0o20, 0o4001), (0o17, 3), (0o11, 0)]
check(run(*half)[-1], (1, 1, 32, 0, 0, 0))
check(run(*half, (1, 1))[-1], (2, 1, 32, 0, 0, 0))
check(run(*half, (3, 2))[-1], (minus_zero, unit + 2, 31, 1, 0, 0))
check(run(*half, (3, 2), (1, 1))[-1], (0, 1, 32, 0, 0, 0))
# 05 multiplies 1.5 by 0.75, 06 multiplies 1 by 0.375.
check(run(*half, (5, 3 * unit // 4))[-1], (3, 0, 0, 0, 0, 0))
check(run(*half, (6, 3 * unit // 8))[-1], (0,) * 6)
# 17 clears the extra places of R and keeps those of S.
rows = run(*half, (0o17, 1), (5, 3 * unit // 4))
check(rows[3][:3], (1, 1, 32))
check(rows[4], (2, 0, 0, 0, 0, 0))
# 07 takes 3.5 / 4 for equal numbers and drops the half of 1.5 / 3.
rows = run((0o20, 0o4001), (0o17, 7), (0o11, 0), (7, 4))
check(rows[3][:3], (minus_zero, 4, 31))
check(rows[-1], (unit, 0, 0, 0, 1, 0))
check(run(*half, (7, 3))[-1], ((2 * unit + 1) // 3, 0, 0, 0, 0, 0))
# Shift counts. The sign shifts too, and 36 or more leaves the extra places.
word = unit + 5
for count in range(64):
    left = (word << count) % (2 * unit)
    neg = left >= unit
    row = run((0o20, count), (0o17, word), (0o11, 0))[-1]
    main = minus_zero - left % unit if neg else left
    check(row, (main, left, 63 * neg, int(left % unit == 0), 0, 0))
    if count:
        moved = (word * 64) >> count
        row = run((0o20, 2048 + count), (0o17, word), (0o11, 0))[-1]
        check(row, (moved // 64, moved // 64, moved % 64, int(moved < 64), 0, 0))
# Count minus zero keeps R with its sign and extra places.
row = run((0o20, 2048), (0o17, word), (0o11, 0))[-1]
check(row, (minus_zero - 5, word, 63, 0, 0, 0))
rows = run((0o20, 2049), (0o17, 7), (0o11, 0), (0o11, 0))
check(rows[-1], (3, 3, 0, 0, 0, 0))
# The sign register then adds one to the multiplicand of 05, once.
held = [(2, unit), (0o17, unit + unit // 2), (0o11, 0)]
check(run(*held)[-1], (minus_zero - unit // 2, unit + unit // 2, 63, 0, 0, 0))
row = run(*held, (5, unit // 2))[-1]
check(row, (minus_zero - 5 * unit // 4, unit, 63, 1, 1, 0))
row = run(*held, (5, unit // 8))[-1]
check(row, (minus_zero - 11 * unit // 16, unit, 63, 1, 0, 0))
row = run(*held, (0o17, unit + unit // 2), (5, unit // 2))[-1]
check(row, (minus_zero - 3 * unit // 4, unit, 63, 1, 0, 0))
# Rounding 35 ones carries after φ, ω and the trigger are read.
check(run((2, ones), (0o17, 1), (5, unit // 2))[-1], (unit, 0, 0, 0, 0, 0))
check(run((2, ones), (0o17, 2), (5, unit // 2))[-1], (unit, 0, 0, 0, 1, 0))
# All 36 digits decide ω in 12, 13 and 14.
for op, sign in [(0o12, 1), (0o13, 1), (0o14, 0)]:
    row = run((2, unit), (op, unit * sign))[-1]
    check(row, (minus_zero, unit, 63, 1 - sign, 0, 0))
    check(run((2, 0), (op, 0))[-1], (0, 0, 0, int(op != 0o14), 0, 0))
# T69 p. 66 and fig. 8.9 at T76. The sign of the constant gives ω.
check(run((0o20, 0o3417))[-1], (0o3417000000, 0o3417000000, 0, 0, 0, 0))
row = run((0o20, 0o7417))[-1]
check(row, (0o1774360777777, 0o403417000000, 63, 1, 0, 0))
print("Rattle arithmetic examples passed")
