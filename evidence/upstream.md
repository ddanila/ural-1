# EMURAL change proposals

These are independent PR drafts for review on the
[fork](https://github.com/ddanila/emural/branches). No submission to
the original project is implied. Each branch has one commit on
[master a64fff04](https://github.com/starling13/emural/tree/a64fff04a446a351d5e8a8c058ddf2357a02df47).
The CPU source and declarations match those on
[architecture_change bb197fbe](https://github.com/starling13/emural/tree/bb197fbeb9065cb7707cde30499041eff626da80).
The latter keeps its library under `qtemural/libural`.

Run `make upstream-regression` with a full clone of ddanila/emural
at `../emural` or set `EMURAL_FIXES`. The [pins](../verification/upstream.json)
identify the exact bases and corrections. The driver extracts files into
temporary directories, builds the branch test against each unchanged
CPU, applies only that branch's CPU delta and rebuilds the same test.
Exit 1 identifies the original discrepancy, 0 a pass. A compilation
error, a different failure or a missing commit fails the comparison.
All six base and fix pairs reproduced and passed. This checks headless CPU
compatibility on both layouts. It does not build the historical Qt trees.

Each branch includes a complete test. Run from the branch root with
`fix` set to the last component of the branch name.

```sh
c++ -std=c++11 -include cstdint -Iecvm -Ilibural tests/"$fix".cpp ecvm/ural_cpu.cpp libural/ural.cpp -o /tmp/"$fix"
"/tmp/$fix"
```

The forced header supplies fixed-width types on current GCC. It keeps an
unrelated header migration out of the patches. See the [edition register](../reference/README.md)
for scan hashes.

## Set ω for negative overflow in addition

[fix/negative-overflow](https://github.com/ddanila/emural/commit/c3b912bea197ccb545afd205ec80b026e70de35d)

The technical description, volume II, p. 36 (T37), rows 1–7, gives
the sign pair 10 and both ω and φ set. The previous 01 comparison
recognized only 11. Check the high sign bit for 01. The test verifies
the example's low bits and φ before testing ω. Other arithmetic paths
are unchanged.

## Load the operand and stop at the next command for 37

[fix/halt-37](https://github.com/ddanila/emural/commit/aedea9946c5ca27fad3b150f77ce767017a6806c)

Krinitsky table 8.1 p. 259 (K33) describes 02 followed by stop.
Smolnikov p. 120 (M121) places the counter at the next instruction.
Register 37 in the idle decoder and reuse the existing transfer.
At Zhdanyuk's address 0131 (Z11 p. 10), test 37 7422 with positive,
negative and zero data and verify S, R, ω and the selected successor.
The prior decoder treated the command as unknown.

## Fetch the correct instruction on overflow

[fix/overflow-fetch](https://github.com/ddanila/emural/commit/bd98471b6d6e0baeaac3967d20766b357941d0c1)

Zhdanyuk p. 6 (Z7) places 07 6242 at 0303. Unblocked overflow
selects 0305 and 02 7304 together even when stopped. Previously the
command was fetched at 0304 before the counter decision. Perform the
skip before the memory read and address-stop check. Exercise all four
block and stop combinations with ½ divided by ¼. The early 0001 variant,
division rounding and decoder timing are outside this change.
