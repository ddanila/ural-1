# Numbers

A number is a binary fraction, smaller than one in magnitude. The point stands directly after the sign (T19).

| Word | Sign | Magnitude | Smallest step |
|---|---|---|---|
| Full | bit 36 | bits 35–1 | 2⁻³⁵ |
| Half | bit 36 | bits 35–19 | 2⁻¹⁷ |

A half word loaded into S or R fills the upper half, and the lower half becomes zero. It is therefore the same fraction with fewer places.

## Direct code

The drum and R store sign and magnitude. A full word is written as twelve octal digits. The first digit contains the sign and the two highest places, so the sign adds 4 to it.

| Value | Direct code |
|---|---|
| +1/2 | 200000000000 |
| −1/2 | 600000000000 |
| +1/8 | 040000000000 |
| −0 | 400000000000 |

## Accumulator code

S holds a negative number as the ones’ complement, and it has two leading places instead of one. They are 00 for a positive number and 11 for a negative number. After an overflow they are 01 or 10. Carry out of the top returns at the bottom (T35). STORE and PRINT convert to direct code.

## Two zeros

+0 and −0 are different words. The rule for ω decides whether they differ. After an addition ω shows only the sign, so −0 sets it. After REG, SHIFT and NORM either zero sets ω. After AND and OR only +0 does (K27 and K29).

Sources · T19 T34 T35 T37 K27 K29
