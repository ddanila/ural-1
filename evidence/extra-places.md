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
  drawings give R no reset before 05 (figs. 8.16 and 8.56), and the text puts
  the multiplicand in R at that point (T135). All 41 places pass to S (figs.
  8.17 and 8.61). No printed example shows this.
- 07 compares only 37 places after tact 1. A remainder between −1 and 0 units
  of digit 1 therefore counts as equal numbers and raises φ. For 3.5 ÷ 4
  units S becomes 0400000000000. This follows from Сп37-30 in fig. 8.19. No
  text mentions it.
- 07 drops the extra places after tact 1. 1.5 ÷ 3 units gives ⅔.

## The sign register

A trigger beside digit 35 holds the sign while R shifts (09-Рг-20, fig. 8.18
T94). It is part of the shift chain in every operation: it shares the reset and
shift line of R, and a delay line joins it to digit 35 without any gate (T93
p. 88, A483 p. 178, fig. 8.58 A423).

- 11 loads it with the sign of R at И1. A shift to the right moves it into
  digit 35, and a shift to the left resets it with R (T157–158, T89).
- **11 with count −0** neither shifts nor resets, so the register keeps the
  sign.
- A transfer loads it with the sign that arrives with a tape word (T95 p. 90),
  so it equals the sign of the word left in R.
- Every other operation leaves it at 0. It is cleared together with xR.
- **05 shifts it into digit 35.** 05 does not reset R at its start. Its first
  pulse only reads the sign, and the second moves the register into digit 35
  (T139 p. 127). The multiplicand is then |R| + 1 instead of |R|. Fig. 8.33
  does not draw the register, but figs. 8.16, 8.18 and 8.58 do.

No text mentions this last effect. It follows from the wiring.

## The carry after rounding in 05

A positive result is rounded by clearing xS at И5. If place 6 was 1, a carry
enters digit 1. The same И5 reads φ, ω and the sign trigger.

| Event | Time after the start of И5 |
|---|---:|
| xS cleared, with no series pulse in the path (T187, T214) | 0 |
| Sign trigger written, end of С100 (T216) | 100 µs |
| φ and ω written, end of С120 (fig. 8.9 T76, T178) | 120 µs |
| Carry through 35 ones reaches the overflow place | 131 µs or more |

Each place delays the carry by a line of 3.75 µs (A43 p. 20) and by its trigger.
И5 is one pulse of С120 (T16). **φ, ω and the sign trigger therefore show the
state before the rounding carry.** Only a carry through all 35 digits can reach
the overflow place, so this matters in two cases:

- A positive sum with 35 ones and place 6 set becomes 1.0 in S with φ = 0.
- 05 with a zero factor after 0 ÷ 0, see [zeros](signs-and-odd-addresses.md).

The schematics print 3.5 µs for the same line (T207, T213). That gives 122 µs
without any trigger delay, so the order stays the same. A negative result is
rounded at И4, 190 µs earlier, and the carry is over before И5.
