# Reproducing the Ural comparison

The [register](../reference/README.md) identifies editions and checksums.
T is the technical description volume 2, K the Krinitsky excerpts,
M Smolnikov and Z Zhdanyuk. Numbers after letters count scans from one.
[Readings](readings.json) give printed pages, rules and confidence.
[Manual fixtures](manual.json) encode the worked examples in octal.
The operands for other tests are constructed data. See the [RTL](../rtl/README.md)
and [Rattle](../formal/rattle/README.md) notes for sequencing assumptions.
[Zeros, signs and odd addresses](signs-and-odd-addresses.md) and the [extra
places of S and R](extra-places.md) are read from the circuits. [Control unit and drum](control-and-drum.md) compares volume III with these
assumptions. [Machine time](clock.md) covers the drum clock and the tapes.
[A real machine on film](film.md) compares a filmed division test with the core.

## Protocol 1

A fixture has a unique lowercase `id`, a `source` key, an `expected` map of
independently checked final fields and optionally a `reading` key in
[discrepancies.csv](../reference/discrepancies.csv). Use one input form.

* `program` is an array of [opcode, direct operand] pairs, two and twelve
  octal digits. CPU runners start at 0100 with full operands at 0400,
  0402 and so on. The overflow switch is blocked. Arithmetic participants
  get the decoded stream. A fresh process starts at zero and keeps its
  own state. The comparator checks 02 setup against direct conversion,
  17 against R, and the CPU fetch sequence against the projection.
* `image` maps four-digit half addresses to six-digit halves. Other cells
  start clear. Supply `entry`, a positive `limit` in tacts and
  `mode` (normal, block or stop). Panel keys stay off and no input device
  is mounted. These tests run only on C and EMURAL. The comparison makes
  no prediction of rotational latency or elapsed mechanical time. That is
  [checked separately](clock.md).

Repeated fetches, skipped commands and the first tact of 30 occur only in
C. `quorum/tacts.py` checks them against the
[rules](control-and-drum.md) and removes them before the comparison, so a
`limit` leaves them out. EMURAL keeps all ones in F after the last pass of a
loop. The adapter reports that value as the cleared counter.

Every remaining tact has a record in the saved replay. Field widths follow the
[contract](../PLAN.md#machine-state). Flags and completion are integers.
Writes are ordered address/half pairs, I/O is ordered event/word pairs.
PC and command describe the fetched successor, held during an unfinished
instruction. EMURAL's final drum dump must match the initial image plus
all traced writes. Unobservable fields are null. A missing required
observation fails the fixture.

T32 p.31 and T35 p.34 distinguish R magnitude and its sign trigger.
At completion of 05, 06 and 07 only, report cleared R as +0. The
`cleared_r` entries preserve each raw value, show the reported value
and flag a negative cleared sign as ambiguous. The replay always keeps
raw values. Both S zeros remain distinct throughout.

The counts enumerate subsets for each observed field at each tact.
A 3–1 split gives three agreeing pairs out of six, one triple out of
four, and zero quartets out of one. Manual checks appear separately.
Failed and unresolved fixtures earn no credit. Each entry in
[disagreements.json](disagreements.json) freezes the exact differing
events, including model names and values. A changed, new or missing
split fails. The extended run also rejects obsolete fixture IDs.
A replay reruns the fixture and checks the entire trace. When a shorter
prefix reproduces the first split, the harness also saves it under
`build/quorum/prefix/` at an instruction boundary for arithmetic or a
tact boundary for CPU programs.

## Measured results

| Suite | Matching | Documented splits | Unresolved | Unexpected |
|---|---:|---:|---:|---:|
| Eight pairs from seed 1958 plus directed cases and product witnesses | 239 | 120 | 0 | 0 |
| All 32 pairs and directed cases | 570 | 144 | 0 | 0 |

All 32 positions are exercised. See [device checks](devices.md) for
group 31 and the three library discrepancies. Most accepted
differences are in zeros, division by zero, the sign trigger and odd full
addresses. There C, RTL and Rattle follow the
[circuits](signs-and-odd-addresses.md) and EMURAL does not. The same holds
for the digits a shift to the right keeps in the [extra
places](extra-places.md) and for the flags of 05 before its rounding carry. No
fixture has an open reading.

`evidence/worked.json` holds [printed examples](readings.json) and programs
worked by hand from the rules.

Seeded 01–06, 10–15, 20 and 26 have final values from exact integer calculation
in `quorum/cases.py`. The report lists the 24 scored fixtures without an
independent final value under “Agreement without an independent result”.
They cover loops, half-word logic, command modification and some stores and
normalizations. Their results still need a check against the books.
23 is tested only with the keys off, as the EMURAL runner cannot set them.

`make quorum-negative` injects 48 faults, all of which score zero. Three
per participant change an S bit, remove ω or interrupt the process. Nine
more give one participant a wrong operand, once per arithmetic opcode.
`make quorum-mutants` changes one line of the C or RTL source at a time and
requires a fixture to notice each of the 72 changes.

* T50–51 pp.47–48. All four models give S = 0320000000000 for
  (91/256)/(7/16) = 13/16, with matching observed division tacts.
  For 1/7 all finish at 0044444444445, as obtained by dividing 2^35
  by seven and rounding on twice the remainder. At division tacts 2
  and 3 EMURAL reports 1777777777774 versus 0000000000001 elsewhere.
  The 36 extended division splits concern intermediate S alone. See
  T142 p.130, T147 p.134 and T149 p.136 for sign and shift timing.
* T42–43 pp.41–42 and T45 p.43. For seed indices 8, 18, 23 (05) and
  13, 29 (06), EMURAL's result matches a single rounding of the exact
  product. The other results match truncation of each shifted partial
  product to six guard places. For magnitudes m and n, sum
  `(m << (i + 6)) >> 35` over set bits i of n. The low six bits
  are respectively 30, 26, 22, 27 and 25 in decimal, below 32, while
  each exact discarded fraction exceeds half. The final S differs
  by one unit. T139 p.127 explicitly orders shift before transfer.
  See the [three rounding calculations](timing.md) and their effect
  on [historical workloads](workloads.md).
* For equal operands and dividends above the divisor all four models agree
  on the final S, ω and φ. EMURAL differs in S or φ during the first three
  tacts. See `division-overflow` in the register.
* T35 p.34 and T127 p.117. With U = 2^35, five copies of U−1 give
  `5*(U-1)*64 mod (2^43-1) = (U-5)*64+1`. Subtracting U−4 gives
  all ones in main S and 00 in the extra places. Clearing the extra
  carry early changes the main result. EMURAL hides those places.
  Its φ stays set longer in this chain and after the overflow skip
  (T72 p.69, Z7 p.6).
* T63–64 pp.60–61 and T72 p.69. In the two overflow normalization
  cases the reconstructed models shift through R on the first tact
  and reset φ. EMURAL retains the operand then and holds φ through
  the second tact. All four keep ω clear on this right-shift path.

The [proof contracts](../formal/rattle/README.md) are separate from
these measurements. In particular the division rounding bound assumes
the Euclidean decomposition and guard comparison. It does not prove
the division recurrence or an entire CPU.
