# The extra places of R and S

Six extra places lie below the 35 digits of the adder S and of the register R.
Place 6 is next to digit 1, place 1 is the lowest. Here xS and xR are their
contents. Pages follow the [readings](readings.json) and A and B the
[CIA scans](../reference/README.md).

## A shift to the right keeps the digits

R shifts as one chain. Digit 1 moves into place 6, and place 1 is lost
(T97 p. 91, fig. 8.61 T210). T54 p. 51 says that a shift is not rounded.
Two printed examples show the result:

| Example | R afterwards | S afterwards |
|---|---|---|
| 11, 11 places to the right (T57 p. 54) | extra 011 011 | extra 011 011 |
| 15, one place to the right, first tact (T66 p. 63) | extra 100 000 | extra 011 111, inverted |

The main digits of T56 and T57 each contain a small misprint. Their extra
places agree with the shift.

## Copies, shifts and resets

1. S to R copies the 35 digits only. xS never reaches R (T98 p. 92, fig. 8.61).
2. R to S copies xR to xS, direct or inverted (T100 p. 94, gates 11-6К-06 and
   11-6К-07). Tacts 2 and 3 of 07 block this. Place 6 alone is blocked while
   a negative product is rounded.
3. Resetting R clears xR, and resetting S clears xS (T87 p. 81, T193, T212).
4. R never shifts to the left. When S shifts to the left in 11 and 15, xS
   stands still and nothing from it enters digit 1 (T87 p. 81, fig. 8.55 T192).
5. 01, 03, 26 and tact 1 of 07 add in 43 places with xS (T102, fig. 8.62 T213).
6. The zero test of R sees 35 digits. The test of S for −0 sees 37 places.
   Neither sees the extra places (T98 p. 92, fig. 8.19).
7. Storing and printing ignore xS and do not round it in (T171–172, T175–176).

## Each operation

| Operation | Uses | xR afterwards | xS afterwards |
|---|---|---|---|
| 00, 21–25, 27, 30, 33–36 | nothing | kept | kept |
| 01, 03, 26 | xS | 0 | low places of the sum |
| 02, 20, 37 | nothing | 0 | 00, or 77 if negative |
| 04, 06, 10, 12–14 | nothing, xS is lost | 0 | as the operation leaves it, 00 or 77 |
| 05 | xR in the multiplicand, xS in the first summand | 0 | 00 or 77 after rounding |
| 07 | xS in tact 1, then the remainder drops it | 0 | 00 or 77 |
| 11 right | xR takes part in the shift | last six digits shifted out | same as xR |
| 11 left, or count +0 | nothing, xS is lost | 0 | 00, or 77 if negative |
| 11, count −0 | xR | kept | same as xR, direct or inverted |
| 15, tact 1 to the right | nothing, xS is lost | the lost digit in place 6 | same as xR, direct or inverted |
| 15, tact 1 to the left or none | nothing | 0 | kept |
| 15, tact 2 | nothing | 0 | 00 to the right, 77 otherwise |
| 16, 32 | nothing | kept | kept |
| 17 | nothing | 0 | kept |
| 31 | nothing | 0 | 00 |

The resets come from figs. 8.15 and 8.16 (T86, T88) and their wiring in
figs. 8.55 and 8.56 (T192, T195). The list in T87 p. 81 names Ум1 where both
drawings have Ум2.

Between commands xR is nonzero only after an 11 to the right. S then equals R
and no later command changes S without clearing R. So only 05 can use it.

## Consequences

- 3 shifted right by one place, minus 2, is −0.5 units. S holds 37 ones with
  xS = 37 and a store writes −0.
- 05 straight after such a shift multiplies by the digits in xR as well. The
  drawings give R no reset before 05 (figs. 8.16 and 8.56). No printed
  example shows this.
- 07 compares only 37 places after tact 1. A remainder between −1 and 0 units
  of digit 1 therefore counts as equal numbers and raises φ. For 3.5 ÷ 4
  units S becomes 0400000000000. This follows from Сп37-30 in fig. 8.19. No
  text mentions it.
- 07 drops the extra places after tact 1. 1.5 ÷ 3 units gives ⅔.

## Open

- A positive 05 whose rounding carries into the overflow place samples φ at
  the same И5 pulse (T140 p. 128). The models read it after the carry.
- After 11 with count −0 and a negative R the sign register keeps the sign
  (fig. 8.18, T94). A following 05 shifts that register into digit 35.
  Fig. 8.33 for 05 does not draw it. The models leave it out.
