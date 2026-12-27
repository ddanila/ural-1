# One control transition

Use the [pinned Rattle toolchain](../README.md) and run
`make -C formal/rattle control-prove` from the repository root.
This builds `build/rattle/control`, checks examples and writes the names of
the checked laws and contracts to `build/verification/rattle.json`.

Each input row is an independent transition. Use ten little-endian unsigned
64-bit integers in this order.

| Input | Meaning |
|---|---|
| pc, cmd | Current 11-bit instruction address and effective 18-bit command |
| f, active | Complemented 12-bit loop counter and one-bit enable |
| omega, key | Condition bit and state of the switch addressed by 23 |
| modifier | Direct-code halfword read for 30, 18 bits |
| overflow | New arithmetic overflow event, allowed only on 01, 03–07 |
| response | 0 normal, 1 blocked, 2 stop on overflow |
| stored | Raw 18-bit command at the resulting PC, after any writes |

Output consists of five integers of the same wire type. They give the
next PC, next F, next enable, effective fetched command and stop request
(0 continue, 1 halt, 2 overflow). The caller supplies the correct memory
reads, condition and switches. The function does not test their consistency
or compute arithmetic. Only the command families below and sequential
successors are covered. Exclude group continuations, manual commands,
device pauses, panel overrides and intermediate tacts.

## Evidence and assumptions

Scan IDs refer to the [registered editions](../../../reference/README.md).
Opcodes are octal. The rules have high confidence except for the conventions
and assumptions described below.

| Scan and printed page | Rule |
|---|---|
| Krinitsky K29–30 pp. 254–255, table 8.1 | 21 branches on ω, 22 always transfers and 23 skips when the addressed switch (1–7) is on. |
| K30–31 pp. 255–256, Smolnikov M120 p. 119, M130–134 pp. 129–133 | 25 complements the twelve address bits. 24 tests for remaining work before advancing. A clear high F bit selects stride two. Add the low eleven F bits extended with ones to a marked command. The carry wraps and a borrow can change the opcode. |
| Technical description, volume III, B433 p. 187, B326 p. 188 | The counter clears in the transition of the 24 or 25 that brings its eleven count bits to 3777. All twelve bits become zero and indexing ends, so the command fetched there is not indexed. The 24 that makes the last step still jumps. A later 24 falls through until the next 25. |
| K32 p. 257, M129 p. 128, M131 p. 130 | 30 converts the direct signed modifier to ones' complement and adds it to the raw following command in the command register. |
| K33 p. 259, M121 p. 120 | Idle opcodes take one tact. 37 loads and halts with the next command selected. The data transfer is outside the projection. |
| Zhdanyuk Z7 p. 6 | An unblocked overflow skips one command even on stop. Use the main text's successor rule. The footnote reports a different destination on early machines. |

The following choices delimit the model. Assume PC arithmetic modulo 2048.
Inactive 24 falls through and leaves F as is.
A distinct enable allows a live zero F on the odd stride-two path (M134).
An active counter at 3777 is unreachable: `reachable` proves that no
transition produces it. For such an input the model holds the counter
cleared. Every opcode except 25 gives next F and enable zero, the fetch is
not indexed and 24 falls through. 25 loads the counter as usual.
The newly selected F applies at fetch. Apply 30 before testing the mark
and allow carries across all 18 positions. A marked group instruction
falls outside M130's valid program domain. Its mechanical indexing is
diagnostic only. Selector zero is taken as off.

The projection works at instruction boundaries. Idle tacts, including those
after a skip or a repeated fetch, and the second tact of 30 are outside it.

## Proof boundary

[Fifteen total functions](src/transition.rt) have contracts against
[AnTT definitions](specs/Lib.antt). The accompanying laws state exact
hypotheses and cover both outcomes of 21, unconditional transfer, selected
switch skip, loop initialization with nonzero and zero counts, branch and
exit, both counter updates, the odd wrap, the clear exactly at 3777,
end-around conservation and closure, marked subtraction, negative
modification above zero, halt and overflow stop with successor selection.
These are one-step results. No termination theorem, general theorem about
zero representations in modification, or correspondence to control
circuitry is claimed.

[The exporter](export.py) reads fully parenthesized natural-number
definitions in dependency order. Its Python AST uses integer division
and subtraction truncated at zero. Division and remainder have positive
constant divisors. [The example check](check.py) evaluates those expressions
and runs the binary on identical rows, including M129, M131, M133–134 and
Z7 examples with supplied context. The exporter, downstream translations,
Rust wire driver, chosen observation boundary and compiler are trusted
alongside the [arithmetic target's toolchain assumptions](../README.md).
