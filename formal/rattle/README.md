# Ural-1 arithmetic in Rattle

From the repository root on x86-64 Linux, use the existing toolchain in
the sibling [Rattle checkout](https://github.com/ddanila/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).

```bash
source ../.iskra-tools/env.sh  # local workstation
make -C formal/rattle prove
```

The target checks the Git revision and the two executables, then runs the
Bazel 9.3.1 proof build and checks examples using Python 3. The first run
can take several minutes for the library proofs. Keep Bazel's cache.
There is no bootstrap step.

## Wire format

Run `build/rattle/ural` once per case. Start from zero. All fields are
little-endian unsigned 64-bit integers. Standard input consists of pairs
of decoded opcode and direct-code 36-bit operand, through EOF. Opcode
numbers in this document are octal. The operations are 01–07, 10–15, 17, 20
and 26. For 11 and 15 supply zero as the operand. For 20 supply the 12-bit
constant, with its sign in bit 11 (zero-based). Use 17 to set R. Standard
output contains six integers per tact in order

1. main S, raw 37 bits including both sign positions
2. R, 35 magnitude bits with the sign trigger in bit 35 (zero-based)
3. the six raw extra positions of S
4. ω
5. φ
6. direct-code drum result on the second tact of 15, zero elsewhere

07 returns four records, 15 two, all others one. No headers, PCs, addresses,
device timing, fetch, stops or memory. A new instruction continues even
after overflow. Unknown operations, incomplete records and overwide
operands are errors. The extra places of R are not on the wire. Odd half-word
operands are outside this model.

## Evidence and assumptions

References are to the [registered technical description, volume 2](../../reference/README.md)
(TU2). T numbers are one-based scan pages. Page references are printed
numbers. The arithmetic rules below have high confidence for the stated
input domains. The mapping to wire fields is an observation convention.

| Operation | Checked pages | Rule |
|---|---|---|
| 02, 01, 03, 26 | T32–33 pp. 31–32, T35–39 pp. 34–38, T70 p. 67, T100 p. 94 | Load or add with modified ones' complement and end-around carry through six extra places. 03 reverses the second sign. 26 suppresses φ. |
| 04 | T38 p. 37, T40–41 pp. 39–40, T133 p. 122 | Transfer S through R to recover its magnitude before subtracting the second magnitude. |
| 05, 06 | T41–43 pp. 40–42, T44 table 8.2, T45–46 pp. 43–44, T140–141 pp. 128–129 | Accumulate shifted partial products with six guard bits. For 06 use S as the multiplicand and clear the sum. 05 also uses the extra places of R and the sign register in the multiplicand. Round on the high guard bit, with the opposite bit sense for a negative result. For a positive result φ, ω and the trigger show the sum before the rounding carry. |
| 07 | T46–48 pp. 44–46, T49 table 8.3, T50–52 pp. 47–49, T83 p. 79, T85 p. 81, T87 p. 83, T100 p. 94, T147 p. 134 | First add the divisor magnitude with sign opposite S. Rotate the 37-bit remainder 18 times per middle tact. After each rotation its sign digit gives the quotient bit and selects adding or subtracting the divisor (T147 p. 134). Compare signs once more to round. |
| 07 flags and finish | T73 p. 70, T98–99 pp. 92–93, T145 p. 132, T148–149 pp. 135–136, T151 p. 138 | Detect minus zero after the first subtraction in the 37 main places only (T98 p. 92). Then drop the extra places of the remainder. For equality and a positive divisor flip φ at tact three. Combine the quotient sign with φ before forcing final φ for equality. Subtract one for a negative quotient. |
| 10 | T52 p. 49, T151–154 pp. 138–140 | Invert the digits of S by its sign digit. Give them the sign of the operand. ω is the new sign. |
| 11 | T52 p. 49, T54 p. 51, T56–57 pp. 53–54, T154–158 pp. 140–143 | Digits 19–24 of S give the count and its sign digit the direction. The sign of the number shifts with the digits. To the right, R shifts with its extra places and S takes a copy of both. To the left, zeros enter and the extra places are cleared. ω tests the 35 digits of R. Count −0 leaves R unchanged. |
| 12, 13, 14 | T55 p. 52, T58–62 pp. 55–59, T72 p. 69, T159–164 pp. 144–148 | Combine 36 digits in direct code. For 12 and 13, ω means that all 36 are zero. For 14 it means that any is one. |
| 20 | T69 p. 66, T76 fig. 8.9, T129 p. 119 | Load the constant into digits 19–29. ω is its sign. |
| 15 | T63–67 pp. 60–64, T99 p. 93, T120–121 pp. 111–112, T166–168 pp. 150–152 | For overflow shift once right through R. The lost digit stays in the top extra place. Otherwise rotate the 37 main digits of S left until the top digit differs from the trigger, also when the copy in R is zero. Write the mantissa and return the exponent in positions 19–24. Return negative zero for zero shifts and for a zero copy. ω stays zero on a right shift. On a left shift it indicates a zero input. |
| 17 | T69 p. 66, T98 p. 92 | Load R, clear its extra places, preserve S, test R magnitude for zero and clear φ. |

The register sign position and sign trigger are distinct on T32 p. 31.
The wire combines the trigger with R magnitude, including after the trigger
takes the result sign (T35 p. 34). The trigger and the sign of S may
differ, after 17 or after 0 ÷ 0 with equal signs. 04, 06 and 12–15 then invert
the digits of S by the trigger. 04 takes them as positive, 06 and 12–14 give
them the sign of the trigger, and 15 stores the overflow digit as the sign. 07 reads
the sign from S. The rules are in
[signs and zeros](../../evidence/signs-and-odd-addresses.md). The rules for
the [extra places](../../evidence/extra-places.md) of R and S are on another
page. Between commands only 11 to the right leaves them nonzero in R, and only
05 or a further 11 can use them there. S can keep its own through 17 and pass
them to 01, 03, 05, 26 or 07.

T129 p. 119 says that ω is always zero after 20. T69 p. 66 says that a negative
constant gives ω = 1, and fig. 8.9 at T76 shows this gate. The runner follows
the drawing.

The [sign register](../../evidence/extra-places.md#the-sign-register) keeps the
sign of a negative R after 11 with count −0. A following 05 then multiplies by
|R| + 1. Every other operation in this model clears it. It is not on the wire.

Zeros follow the same page. The runner has no special case for them.
A zero multiplier adds nothing. A zero multiplicand with a negative product
adds −0 for each one in the multiplier. Division by zero runs the ordinary
steps, and φ is 1.

After 0 ÷ 0 with equal signs the six extra places of S are ones. A following
05 with a zero factor rounds up into the sign. φ, ω and the trigger are read
[before this carry](../../evidence/extra-places.md#the-carry-after-rounding-in-05),
so φ is 1 and the other two are 0. The extra places of S are then zero.

Treat oversized dividends beyond the
one-place normalization range as exploratory. The intermediate quotient
is right-aligned in 36 places, initially zero, and exposes its top six in
the extra positions. The final inverse transfer for negative division
fills those positions with ones (T100 p. 94 and T151 p. 138). No circuit
or propagation timing is asserted.

## What is proved

[AnTT](specs/Lib.antt) works over natural numbers. The ten total
functions in [adder.rt](src/adder.rt) carry contracts against those
definitions. The following claims concern 43-bit raw codes and magnitudes
in units of 2^-41.

- `signed` and `sign` recover both magnitude and sign, including both
  zeros, for every magnitude below 2^42.
- `carry` gives the exact conservation equation. For two codes the raw
  result plus (2^43 − 1) times the carry out equals their ordinary sum.
  `closed` bounds that result. `commutes` permits swapping operands.
- `like_signs` and `unlike_signs` identify the signed sum for operands
  each below unity in magnitude. Opposite signs at equal magnitude
  produce minus zero. `flags` equates the overflow interval with
  magnitude at least unity, including both overflow directions.
- `equal_main` states that the test for equal numbers reads the 37 main places.
  `equal_range` states that it holds for −0 and for every negative remainder
  smaller than one unit of digit 1.
- `right_chain` states that a shift to the right moves digit 1 into the top
  extra place and loses the lowest one. `right_loss` gives the exact loss.
  `right_sign` states that the sign register enters digit 35 on the first shift.
  `inverse_copy` states that an inverse copy inverts main and extra places.
- `nearest`, `limit` and `lower` prove rounding to the nearest multiple
  of 64, ties away from zero, with error at most 32 guard units.
  `positive_guard` and `negative_guard` prove the corresponding raw
  bit rule, including the final six positions, for every code of each
  sign. The bound concerns the magnitude before re-encoding. A rounded
  magnitude of 2^42 is outside the representable range.
- `quiet_carry` and `late_carry` cover the flags of 05 for positive sums below
  unity. The rounding carry changes the overflow test only for 35 ones with
  the top extra place set. `sampled` then shows no overflow and `finish` does.
- `below_half`, `at_least_half` and `division_rounding` cover an unsigned
  proper fraction with 0 ≤ a < d < 2^35. Assume an exact Euclidean
  decomposition 2^35 a = d q + r with 0 ≤ r < d and a guard bit set
  exactly when 2r ≥ d. The rounded quotient Q keeps q below half and
  increments q at or above half, so hypothetical ties round upward.
  The proved bound is −d < 2(d Q − 2^35 a) ≤ d, at most half a quotient
  unit. This theorem concerns the mathematical rounding step. It assumes
  the invariant and guard comparison that would connect this step to the
  non-restoring division tacts. That invariant requires a dividend with clear
  extra places. After a shift to the right the first tact uses these places
  and the later tacts drop them, so the theorem does not describe that
  quotient. For example, 1.5 ÷ 3 units gives ⅔.

These proofs assume the specified widths, code convention and guard-bit
input. They do not prove accuracy relative to an untruncated real
product. The Rust-dialect [driver](src/main.rt), instruction sequencing,
division recurrence, shift counts and direction, 10, 12–14, 20, normalization,
resets of the extra places and the sign register, flags dispatch, I/O and agreement with historical
hardware are outside the contracts and only tested. Trust the pinned research compiler,
checker and native natural-number extension subject to the
[toolchain limitations](https://github.com/ddanila/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md).

## Control transition

A [separate target](control/README.md) checks successor selection, loop
state, modification, indexing and stop requests. Run `make control-prove`
from this directory with the same toolchain.
