# Multiplication pulses

Run `make -C formal/rattle product-prove` from the checkout root with
the [pinned compiler](../README.md). Bazel checks seven total functions
against the natural-number definitions and checks eleven laws. The
baseline code generator is selected to bound compiler resource use.

The [evidence and timing notes](../../../evidence/timing.md) explain T42,
T44–45 and T137–141. Each input record is three little-endian unsigned
64-bit integers. Supply the raw 43-bit initial sum (zero for 06) and
two direct-code 36-bit words, multiplicand first. Each of the 35 output
triples gives the shifted magnitude with six extra places, selection bit
and resulting raw sum. One final integer gives the corrected 43-bit sum.

The residual and accumulation laws propagate a floor invariant and a
bound on discarded magnitude under the stated input hypotheses. The carry
law accounts for the end-around carry. The nearest and guard laws apply
to the stored sum. The loop in the Rust driver, I/O, sign preparation,
and reachability of input states are outside these local proofs.
The laws allow a multiplicand with extra places, which 05 has after a shift to
the right. `residual` and `accumulate` also hold for the multiplicand |R| + 1,
which 05 has after 11 with count −0 and a negative R. `narrowing` does not cover
its first shift. The driver starts with clear extra places and a clear sign
register, so its records and examples cover neither case. The
executable checks exercise table 8.2 and the guard threshold. The larger
comparison also runs the independent architectural arithmetic target.
