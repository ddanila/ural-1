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
