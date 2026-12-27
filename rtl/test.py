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

# Expected values below follow evidence/signs-and-odd-addresses.md.
def code(word):
    """Main 37 digits of S for a direct word. Negative digits are inverted."""
    return minus_zero - (word - sign) if word & sign else word


def product(main):
    """Last row of 05 or 06 without overflow. The trigger and omega follow S."""
    negative = main >> 36
    return main, sign * negative, 63 * negative, negative, 0, 0


# Multiplication with zeros, all signs. S is the sum in 05.
for a in (0, sign):
    for b in (0, sign):
        for x in (0, 3, half):
            assert run((2, a + x), (6, b))[-1] == product(0)
            for total in (0, sign, 3, sign + 3):
                assert run((2, total), (0o17, a + x), (5, b))[-1] == product(code(total))
        for y in (1, half, sign - 1):
            assert run((2, a), (6, b + y))[-1] == product(code(a ^ b))
            for total in (0, sign, 3, sign + 3):
                changed = a ^ b if total == 0 else total
                assert run((2, total), (0o17, a), (5, b + y))[-1] == product(code(changed))

# Division of zero and by zero. The pair of leading digits is sign, overflow.
for a in (0, sign):
    for b in (0, sign):
        assert run((2, a), (7, b + 7))[-1] == (0, 0, 0, 0, 0, 0)
        assert run((2, a), (7, b))[-1] == (
            (sign + sign - 1, sign, 63, 1, 1, 0) if a == b else (0, 0, 0, 0, 1, 0))
        for n in (1, 5, 6, sign - 2, sign - 1):
            even = n + n % 2
            if even == sign:
                wanted = (sign, 0, 0, 0, 1, 0)
            elif a == b:
                wanted = (sign + sign - even, 0, 0, 0, 1, 0)
            else:
                wanted = (2 * sign + even - 1, sign, 63, 1, 1, 0)
            assert run((2, a + n), (7, b))[-1] == wanted

# The trigger and the sign of S differ after 17. It selects the digits read
# from S. For 3 and -3 the wrong inversion gives the magnitude 2**35 - 4.
for a, b in ((0, sign), (sign, 0)):
    setup = (2, a + 3), (0o17, b + 1)
    assert run(*setup)[-1] == (code(a + 3), b + 1, 63 * (a > 0), 0, 0, 0)
    assert run(*setup, (4, 1))[-1] == (sign - 5, 1, 0, 0, 0, 0)
    assert run(*setup, (6, half))[-1] == product(code(b + half - 2))
    # 5/8 is 0.101. One rotation brings a digit unlike the trigger to the top.
    # The overflow digit then supplies the sign of the stored word.
    assert run((2, a + 5 * (sign // 8)), (0o17, b + 1), (0o15, 0))[-1] == (
        minus_zero - (1 << 18), sign + (1 << 18), 63, 0, 0,
        b + sign - 1 - sign // 4)
# All 35 digits equal the trigger, so R gets zero. Rotation by 35 places brings
# the old sign to the top. The digits are then 00 and 33 ones, or the inverse.
for a, b, stored in ((0, sign, 0o700000000000), (sign, 0, 0o300000000000)):
    assert run((2, a + sign - 1), (0o17, b + 1), (0o15, 0))[-1] == (
        minus_zero, sign, 63, 1, 0, stored)
# After 0 / 0 the trigger is one and S is 01 followed by ones, so R gets zero.
zeros = (2, 0), (7, 0)
assert run(*zeros, (4, 1))[-1] == (minus_zero - 1, sign + 1, 63, 1, 0, 0)
assert run(*zeros, (6, half))[-1] == product(minus_zero)
assert run(*zeros, (6, sign + half))[-1] == product(0)
assert run(*zeros, (0o15, 0))[-2:] == [
    (minus_zero - half, sign + half, 63, 0, 0, 0),
    (1 << 18, 1 << 18, 0, 0, 0, sign + half),
]

# Printed examples T53, T56, T57, T59, T61 and T62. The signs of T53 follow
# its third row, as the final row has a misprint. T56 and T57 print one extra
# group of digits.
SIGN, SHIFT, AND, OR, DIFFER, NORM, R, CONST = 8, 9, 10, 11, 12, 13, 15, 16
assert run((2, 0o235353740152), (SIGN, 0o571725255356))[-1] == (
    0o1542424037625, 0o635353740152, 63, 1, 0, 0)
assert run((CONST, 0o0013), (R, 0o666515171577), (SHIFT, 0))[-1] == (
    0o1713031003777, 0o464746774000, 63, 0, 0, 0)
assert run((CONST, 0o4013), (R, 0o266515171577), (SHIFT, 0)) == [
    (0o1777764777777, 0o400013000000, 63, 1, 0, 0),
    (0o1777764777777, 0o266515171577, 63, 0, 0, 0),
    (0o0000055523236, 0o000055523236, 0o33, 0, 0, 0)]
assert run((2, 0o644222444223), (AND, 0o007770007770))[-1] == (
    0o4220004220, 0o4220004220, 0, 0, 0, 0)
assert run((2, 0o152000552000), (OR, 0o407770007770))[-1] == (
    0o1620007220007, 0o557770557770, 63, 0, 0, 0)
assert run((2, 0o314770077005), (DIFFER, 0o252007777000))[-1] == (
    0o146777700005, 0o146777700005, 0, 1, 0, 0)
# The first tact of T66 leaves the lost digit in the extra places.
assert run((2, 0o777777777777), (3, 0o223000000000), (NORM, 0))[-2:] == [
    (0o1466400000000, 0o711377777777, 0o37, 0, 0, 0),
    (1 << 18, 1 << 18, 0, 0, 0, 0o711377777777)]

# Omega of 12 and 13 needs 36 zeros. 14 reports any difference.
for op, a, b, word, omega in (
        (AND, sign + 5, 2, 0, 1), (AND, sign + 5, sign + 2, sign, 0),
        (OR, 0, 0, 0, 1), (OR, sign, 0, sign, 0),
        (DIFFER, sign + 5, sign + 5, 0, 0), (DIFFER, sign + 5, 5, sign, 1)):
    assert run((2, a), (op, b))[-1] == (
        code(word), word, 63 * (word >> 35), omega, 0, 0)
# 20 puts eleven digits in places 19 to 29 and the sign in place 12.
assert run((CONST, 0o3777))[-1] == (0o3777 << 18, 0o3777 << 18, 0, 0, 0, 0)
assert run((CONST, 0o7777))[-1] == (
    minus_zero - (0o3777 << 18), sign + (0o3777 << 18), 63, 1, 0, 0)
# With the trigger unlike S, 10 reads S by its own sign, 12 by the trigger.
split = (2, 3), (R, sign + 1)
assert run(*split, (SIGN, 0))[-1] == (3, 3, 0, 0, 0, 0)
assert run(*split, (AND, sign + 7))[-1] == (code(sign + 4), sign + 4, 63, 0, 0, 0)

# 11 shifts all 36 digits. The counter has six places, so 64 counts as zero.
for count, word, wanted in (
        (0o1, sign + half // 2, half), (0o1, half, sign), (0o44, sign - 1, 0),
        (0o100, sign + 5, sign + 5), (0o4100, sign + 5, sign + 5),
        (0o4043, sign, 1), (0o4043, sign + half, 1)):
    zero = not wanted % sign
    low = 0o40 if (count, word) == (0o4043, sign + half) else 0
    assert run((CONST, count), (R, word), (SHIFT, 0))[-1] == (
        code(wanted), wanted, 63 if wanted & sign else low, zero, 0, 0)

# Extra places, from evidence/extra-places.md. 3 >> 1 is 1.5, so S and R hold
# one unit and 40 octal in the extra places. The rows give S and its extra
# places after further commands, the last one in full.
shifted = (CONST, 0o4001), (R, 3), (SHIFT, 0)
assert run(*shifted)[-1] == (1, 1, 32, 0, 0, 0)
three_quarters = 3 << 33
for commands, wanted in (
        ([(1, 1)], (2, 1, 32, 0, 0, 0)),
        ([(3, 2)], (minus_zero, sign + 2, 31, 1, 0, 0)),
        ([(3, 2), (1, 1)], (0, 1, 32, 0, 0, 0)),
        ([(0o26, sign + 1)], (0, 1, 32, 0, 0, 0)),
        ([(2, 5)], (5, 5, 0, 0, 0, 0)),
        ([(4, 5)], (minus_zero - 4, sign + 5, 63, 1, 0, 0)),
        ([(SIGN, sign + 1)], (minus_zero - 1, sign + 1, 63, 1, 0, 0)),
        ([(AND, 1)], (1, 1, 0, 0, 0, 0)),
        ([(DIFFER, 1)], (0, 0, 0, 0, 0, 0)),
        # 1.5 + 1.5 * 0.75 = 2.625 and 1.5 - 1.5 * 0.75 = 0.375.
        ([(5, three_quarters)], (3, 0, 0, 0, 0, 0)),
        ([(5, sign + three_quarters)], (0, 0, 0, 0, 0, 0)),
        # 17 clears the places of R only. 1.5 + 1 * 0.75 = 2.25.
        ([(R, 1)], (1, 1, 32, 0, 0, 0)),
        ([(R, 1), (5, three_quarters)], (2, 0, 0, 0, 0, 0)),
        # -0.5 rounds to -1 and -0.25 to -0.
        ([(3, 2), (R, 1), (5, 0)], product(minus_zero - 1)),
        ([(3, 2), (R, 1), (5, half // 2)], product(minus_zero)),
        # 06 takes the digits of S only. 1 * 0.375 rounds to 0.
        ([(6, 3 << 32)], (0, 0, 0, 0, 0, 0)),
        # A second shift with count +0, S holding zero digits.
        ([(SHIFT, 0)], (1, 1, 0, 0, 0, 0))):
    assert run(*shifted, *commands)[-1] == wanted, commands
# 15 keeps the places of S while it rotates and does not pull them in.
assert run(*shifted, (NORM, 0))[-2:] == [
    (half, 1, 32, 0, 0, 0),
    (minus_zero - (34 << 18), sign + (34 << 18), 63, 0, 0, half)]
# 07 sees 37 places after tact one. 3.5 / 4 counts as equal, 1.5 / 3 is 2/3.
rows = run((CONST, 0o4001), (R, 7), (SHIFT, 0), (7, 4))
assert rows[3] == (minus_zero, 4, 31, 0, 0, 0) and rows[-1] == (sign, 0, 0, 0, 1, 0)
rows = run(*shifted, (7, 3))
assert rows[3] == (minus_zero - 1, 3, 31, 0, 0, 0)
assert rows[-1] == ((2 * sign + 1) // 3, 0, 0, 0, 0, 0)

# 11 with count -0 leaves the sign in the register beside digit 35. 05 then
# multiplies by 1 + 1/2 instead of 1/2. S is -1/2 before the product.
eighth = half // 4
signed = (2, sign), (R, sign + half), (SHIFT, 0)
assert run(*signed)[-1] == (code(sign + half), sign + half, 63, 0, 0, 0)
for commands, wanted in (
        ([(5, half)], (minus_zero - 10 * eighth, sign, 63, 1, 1, 0)),
        ([(5, eighth)], (minus_zero - 11 * eighth // 2, sign, 63, 1, 0, 0)),
        # 17, 11 with count +0 and a shift to the right clear it.
        ([(R, sign + half), (5, half)], product(minus_zero - 6 * eighth)),
        ([(2, 0), (R, sign + half), (SHIFT, 0), (5, half)],
         product(minus_zero - 6 * eighth)),
        # -1/2 shifted by one place is 1/2 + 1/4, and 3/4 + 3/8 overflows.
        ([(CONST, 0o4001), (R, sign + half), (SHIFT, 0), (5, half)],
         (9 * eighth, 0, 0, 0, 1, 0)),
        # 06 takes the digits of S only.
        ([(6, half)], product(minus_zero - 2 * eighth))):
    assert run(*signed, *commands)[-1] == wanted, commands
# Omega, phi and the trigger of a positive 05 miss the rounding carry.
# Plain addition of one unit gives the same S with phi set.
ones = (2, sign - 1)
assert run(ones, (R, 1), (5, half))[-1] == (sign, 0, 0, 0, 0, 0)
assert run(ones, (R, 2), (5, half))[-1] == (sign, 0, 0, 0, 1, 0)
for factors in (((R, 3), (5, 0)), ((R, 0), (5, 3))):
    assert run(*zeros, *factors)[-1] == (2 * sign, 0, 0, 0, 1, 0)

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
