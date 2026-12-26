# C control proof

Run `make -C formal/c equivalence-c` after generating
`build/verification/ref.h` from the repository root. The driver requires
CBMC 6.6.0 and Python 3.10 or later. It compiles the pinned
`machines/ural1/ural1.c` directly and calls `ural1_tact` once. The proof
uses CBMC's array theory, standard checks and unwinding assertions at
bound three. Every reported property must pass. The bound applies to
loops inside that one call.

## Domain and evidence

Scan identifiers refer to [the source register](../../reference/README.md)
and [evidence readings](../../evidence/readings.json). Opcodes here are octal.

* Krinitsky, table 8.1, K29–31 pp. 254–256 and K33 p. 259 cover branches
  21–23, loop control 24–25, idle positions 00, 27, 33, 35, 36 and halt 37.
  Smolnikov M120–121 pp. 119–120 describes the complemented counter and
  halt at the next command. K32 p. 257 and M120 p. 119 describe 30
  modifying the following command. The specific bit operations on unusual
  inputs, including key zero and stride-two underflow, are model conventions.
* For 01, the production adder supplies the new φ to the reference.
  Zhdanyuk Z7 p. 6 describes all three responses. This checks their
  control effects, including the fetch after overflow stop. It does not
  independently check arithmetic or detection of overflow (technical
  description T35 p. 34). The sticky lamp check is a software invariant.
* The separate halt assertions compare R, S, the six extra bits and ω
  with the transfer encoding, including negative zero (K33 p. 259,
  T34 p. 33). They exclude odd full addresses. Control checks still
  exercise these addresses as implementation inputs.

Start in the running state at phase zero, device idle, listing off,
repeat, command hold and address stop off. The effective command, PC,
counter, activation bit, keys, data registers and flags vary independently.
There is no requirement that an earlier instruction reached this state.
The automatic drum array is symbolic under CBMC. Constrain only operand
halves and the specification's fetch cell to 18 bits. Guess that cell's
address before execution and require it to equal the specification's next
PC afterward. This preserves aliasing even if the implementation chooses
a different PC. The specification's PC must be independent of fetched data.
The event check covers completion and reported writes. It does not compare
whole drum images.

## Witnesses

The driver leaves raw CBMC logs and mutant sources under
`build/verification/`. In a separate run each negated reachability goal
must fail. Two further runs change the loop stride and the low bit of
negative modifier conversion in temporary copies of the production core.
Each must fail its designated equality.

`c.json` contains decimal integers. To reconstruct a witness, use the
input registers, set the drum at the low 11 bits of `cmd` to `hi`, and for
even full operands set the next cell to `lo`. Set the cell at
`expected.next_pc` to `stored`. Other cells can be zero. The input
`phi` is the prior flag and `overflow` is the event observed during the
step. The `actual` fields in mutation witnesses belong to the faulty copy.
