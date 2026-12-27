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
numbers in this document are octal. For 15 supply zero as the operand.
Use 17 to set R. Standard output contains six integers per tact in order

1. main S, raw 37 bits including both sign positions
2. R, 35 magnitude bits with the sign trigger in bit 35 (zero-based)
3. the six raw extra positions of S
4. ω
5. φ
6. direct-code drum result on the second tact of 15, zero elsewhere

07 returns four records, 15 two, all others one. No headers, PCs, addresses,
device timing, fetch, stops or memory. A new instruction continues even
after overflow. Unknown operations, incomplete records and overwide
operands are errors.

## Evidence and assumptions

References are to the [registered technical description, volume 2](../../reference/README.md)
(TU2). T numbers are one-based scan pages. Page references are printed
numbers. The arithmetic rules below have high confidence for the stated
input domains. The mapping to wire fields is an observation convention.

| Operation | Checked pages | Rule |
|---|---|---|
| 02, 01, 03, 26 | T32–33 pp. 31–32, T35–39 pp. 34–38, T70 p. 67, T100 p. 94 | Load or add with modified ones' complement and end-around carry through six extra places. 03 reverses the second sign. 26 suppresses φ. |
| 04 | T38 p. 37, T40–41 pp. 39–40, T133 p. 122 | Transfer S through R to recover its magnitude before subtracting the second magnitude. |
| 05, 06 | T41–43 pp. 40–42, T44 table 8.2, T45–46 pp. 43–44, T140–141 pp. 128–129 | Accumulate shifted partial products with six guard bits. For 06 use S as the multiplicand and clear the sum. Round on the high guard bit, with the opposite bit sense for a negative result. |
| 07 | T46–48 pp. 44–46, T49 table 8.3, T50–52 pp. 47–49, T83 p. 79, T85 p. 81, T87 p. 83, T100 p. 94, T147 p. 134 | First add the divisor magnitude with sign opposite S. Rotate the 37-bit remainder 18 times per middle tact. After each rotation its sign digit gives the quotient bit and selects adding or subtracting the divisor (T147 p. 134). Compare signs once more to round. |
| 07 flags and finish | T73 p. 70, T98–99 pp. 92–93, T145 p. 132, T148–149 pp. 135–136, T151 p. 138 | Detect minus zero after the first subtraction. For equality and a positive divisor flip φ at tact three. Combine the quotient sign with φ before forcing final φ for equality. Subtract one for a negative quotient. |
| 15 | T63–67 pp. 60–64, T99 p. 93, T120–121 pp. 111–112, T166–168 pp. 150–152 | For overflow shift once right through R. Otherwise rotate the 37 main digits of S left until the top digit differs from the trigger, also when the copy in R is zero. Write the mantissa and return the exponent in positions 19–24. Return negative zero for zero shifts and for a zero copy. ω stays zero on a right shift. On a left shift it indicates a zero input. |
| 17 | T69 p. 66, T98 p. 92 | Load R, preserve S, test R magnitude for zero and clear φ. |

The register sign position and sign trigger are distinct on T32 p. 31.
The wire combines the trigger with R magnitude, including after the trigger
takes the result sign (T35 p. 34). The trigger and the sign of S may
differ, after 17 or after 0 ÷ 0 with equal signs. 04, 06 and 15 then invert
the digits of S by the trigger. 04 takes them as positive, 06 gives them the
sign of the trigger, and 15 stores the overflow digit as the sign. 07 reads
the sign from S. The rules are in
[signs and zeros](../../evidence/signs-and-odd-addresses.md). The extra
positions of R are internal and assumed clear on a new full-word load.

Zeros follow the same page. The runner has no special case for them.
A zero multiplier adds nothing. A zero multiplicand with a negative product
adds −0 for each one in the multiplier. Division by zero runs the ordinary
steps, and φ is 1.

After 0 ÷ 0 with equal signs the six extra places of S are ones. A following
05 with a zero factor rounds up into the sign. Whether ω and the trigger see
that sign is **unresolved**. The runner reads the sign after the carry, so both
are 1. It leaves the extra places zero and sets φ from the two sign digits.
These last two results are choices of this participant.

Treat oversized dividends beyond the
one-place normalization range as exploratory. The intermediate quotient
is right-aligned in 36 places, initially zero, and exposes its top six in
the extra positions. The final inverse transfer for negative division
fills those positions with ones (T100 p. 94 and T151 p. 138). No circuit
or propagation timing is asserted.

## What is proved

[AnTT](specs/Lib.antt) works over natural numbers. The seven total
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
- `nearest`, `limit` and `lower` prove rounding to the nearest multiple
  of 64, ties away from zero, with error at most 32 guard units.
  `positive_guard` and `negative_guard` prove the corresponding raw
  bit rule, including the final six positions, for every code of each
  sign. The bound concerns the magnitude before re-encoding. A rounded
  magnitude of 2^42 is outside the representable range.
- `below_half`, `at_least_half` and `division_rounding` cover an unsigned
  proper fraction with 0 ≤ a < d < 2^35. Assume an exact Euclidean
  decomposition 2^35 a = d q + r with 0 ≤ r < d and a guard bit set
  exactly when 2r ≥ d. The rounded quotient Q keeps q below half and
  increments q at or above half, so hypothetical ties round upward.
  The proved bound is −d < 2(d Q − 2^35 a) ≤ d, at most half a quotient
  unit. This theorem concerns the mathematical rounding step. It assumes
  the invariant and guard comparison that would connect this step to the
  non-restoring division tacts.

These proofs assume the specified widths, code convention and guard-bit
input. They do not prove accuracy relative to an untruncated real
product. The Rust-dialect [driver](src/main.rt), instruction sequencing,
division recurrence, normalization, flags dispatch, I/O and agreement with historical
hardware are outside the contracts. Trust the pinned research compiler,
checker and native natural-number extension subject to the
[toolchain limitations](https://github.com/ddanila/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/docs/THREAT_MODEL.md).

## Control transition

A [separate target](control/README.md) checks successor selection, loop
state, modification, indexing and stop requests. Run `make control-prove`
from this directory with the same toolchain.
