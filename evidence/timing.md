# Arithmetic timing and rounding

## Reproduction

Use the [Linux setup](../README.md) and full [proof prerequisites](verification.md).
The native runner accepts `--arithmetic FILE` with its ordinary tact stream
or `--summary`. It writes one JSON line per arithmetic tact. Raw register
values in the file are decimal. The [native interface](../third_party/dac-emulation/machines/ural1/README.md)
defines the fields. Tracing is opt-in. The diagnostic executable that changes
rounding is separate from the visitor build.

```sh
make timing-test quorum-timing
make timing-replay CASE=build/timing/replay/accumulate.json
make rounding-audit
make verification-report
make timing-replay CASE=build/timing/seeded/random-694.json
```

The smoke comparison uses 80 generated products plus 109 directed traces.
The full report uses 10,000 products from seed 1958. Each group of 20 runs
straight through with overflow blocking and explicit loads. For each product
the test checks 35 partial sums in C, RTL and the Rattle product runner.
The frozen Rattle arithmetic runner checks architecturally visible results.
EMURAL exposes no intermediate multiplier state. Count each runner once.
A seeded split saves a small independent program. Replaying it writes the
detailed trace under `build/timing/replay/`. Timings start at the traced
instruction. Setup instructions are excluded.

## Why the low bit differs

Scan identifiers refer to [these editions](../reference/README.md).
The technical description II, T41–43 pp. 40–42, T137–141 pp. 125–129
and table 8.2 (T44) specify the following sequence with high confidence.
The table has three misprinted groups, at pulse 2 (sign of S), pulse 3 (sum) and
pulse 4 (second copy of the partial product). Its own next lines correct them.

1. For 05 keep the addend in S and multiply R by the memory operand.
   For 06 transfer S to R in direct code and clear S. Form the product
   sign on the first input pulse. This pulse cannot shift R.
2. On each of the next 35 pulses shift R right through six extra places.
   Only a selected multiplier bit gates the shifted value into S. T42
   explicitly describes losing low bits on shift. T138–139 specify the
   gate order and T140 specifies the final correction. No further storage
   for the lost bits appears in this path.
3. For a negative result with high guard zero, apply the negative correction
   at И4. At И5 handle the positive guard carry and restore the six places
   to the sign. T45 p. 43 gives raw octal S with guards
   `170671777775620` before correction and `170671777775577` after.
   K25 p. 250 confirms the operation and register clear.

For magnitude integers m and n, one retained unit is 2⁻³⁵. In guard units
the selected terms are floor(m × 64 / 2ʲ) for multiplier bit 35−j, j from
1 through 35. The first six shifts lose nothing. Each remaining term loses
less than one guard unit, so the total loss is below 29/64 of a retained
unit before final rounding. The final rounding error relative to the stored
sum is bounded by 32 guard units. These bounds refer to different stages.
The Python calculation uses independent floors, avoiding a shared shift loop.

The audit separates three hypotheses.

| Calculation | Distinguishing observation |
|---|---|
| Cut each shifted term, then round the sum | 06 with decimal magnitudes 3 and 5726623062 gives 31 guard units and rounds to 0 in either order. |
| Cut the full product once to six places before adding S | For seed index 694, 05 gives decimal 3300866257. This rule fits EMURAL's observed S throughout the generated corpus. |
| Round the exact combined result | Index 694 gives 3300866256. The small 06 example gives 1. |

Of 5,000 inputs per opcode, the per-shift and single-cut results differ
on 508 accumulations and 494 plain multiplications. Single-cut and exact
combined rounding differ on 33 accumulations. This is a characterization
of observed outputs only. The historical choice rests on T42 and T139.

### First differing products

All three first differences are 06. Values and addresses below are octal.
Direct, punched and magnetic reload runs each check the complete final drum
and printer against the independent [workload replays](workloads.md).
The exact diagnostic build reproduces EMURAL on these nine paths.
The original workflow keeps all three numerical tolerance checks.

| Job | Direct PC | Punched / reload PC | S with shifted terms | S with exact rounding |
|---|---|---|---|---|
| Sine | 1215 | 0615 | 0005015256627 | 0005015256630 |
| Tangent | 1211 | 0611 | 0040125675361 | 0040125675362 |
| Linear programming | 0664 | 0664 | 1676314727554 | 1676314727553 |

`build/timing/rounding.json` includes the operands, selected terms, partial
sums and first differing instruction for every path. The comparison aligns
executed products by PC and command because loaders count startup differently.

### Zero and register signs

[Yushchenko](../reference/books/README.md) Y213 p. 210 explicitly states
that 06 with a nonzero first operand and either zero multiplier produces +0.
In the reverse order use sign parity. T139 p. 127 supports the asymmetry.
No one-bit gate transfers a signed zero for an all-zero multiplier.
This specific rule takes precedence over the general sign statement on
T141. [All zero cases](signs-and-odd-addresses.md#multiplication-with-zeros)
follow from the same circuit. The traces keep raw R,
report cleared magnitude as +0 at completion and flag negative sign latches.

## Time base and observation limits

T7–11 table 7.2 overlaps fetch with execution and holds the counter during
multi-tact work. T12–16 §7.2 and T21–22 §8.2 define one revolution per
tact at 6,000 rpm. The clock file uses integer nanoseconds. The two initial
150 µs intervals, fifty 190 µs intervals and final 200 µs total 10 ms.
И1–И5 use С120 positions 1, 2, 51, 52 and 53. И6 starts at the trailing
edge of И5. С50, С100 and С120 share leading edges with С53.

The four 512-pulse С2048 groups and С4 gaps follow T13 and fig. 7.2.
Widths of short pulses are ranges. For interpolation we assume a 334 µs
lead, 1,873 µs per group, 22 µs between groups, uniform spacing within a
group and a С4 edge 10 µs before it. These nominal positions are estimates.
A row sweep tests all 512 positions assuming the first following С53 slot
can start a burst. The directed trace uses fig. 8.34's illustrated А5
bursts starting at slots 5, 15, 25 and 35. T140 makes the actual start
address-dependent. No absolute head delay or program runtime is inferred.

For 07 the timing reference is T46 p. 44 and T142–151 pp. 130–138,
figs. 8.35–39. T142 saves the sign at И2, subtracts at И3 and tests
for unchanged sign at И5 of tact one. A negative-zero difference sets K.
T145 retains these triggers. Two middle tacts each perform 18 А6 steps
380 µs apart. The first bit is the sign. T149 adjusts φ at И5 of tact
three for equality with a positive divisor. Tact four clears R, transfers
36 positions, restores the sign, applies φ and forces φ for equality at
И4, then corrects a negative quotient at И5. K26 p. 251 specifies the
final overflow condition. EMURAL exposes φ only at completion in these
overflow examples. [Division by zero](signs-and-odd-addresses.md#division-by-zero-and-of-zero)
follows the same steps.

The trace maps observed changes to nominal pulse edges. Division remainders
are checked between C and RTL, with the final transfer sequence sampled in
RTL alone. The final transfer sample includes correction. Architectural
samples are attached to the last listed event of each tact. No physical
delays were measured. [C](../formal/c/README.md) and [RTL](../rtl/README.md)
proofs cover arbitrary local steps. They do not prove whole-program timing,
reachability or equivalence of complete arithmetic units.
