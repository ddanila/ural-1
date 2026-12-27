# Zeros, signs and odd addresses

These rules come from the functional and wiring diagrams of the technical
description, checked against its text and the programming books. Two separate
readings of the drawings agree on them. A and B are pages of the two scans of
the description, T is the other scan of volume II. See the
[reference index](../reference/README.md).

## Registers and names

- **S** has a sign digit А2, an overflow digit А3, 35 digits and six guard
  digits. Negative numbers are inverted in all 43 places. −0 is all ones.
- **R** has 35 digits in direct code. Its sign is the **sign trigger** А1, one
  flip-flop shared by R and S (T105–106 pp. 99–100, fig. 8.22 A529).

А1 and А2 normally agree. They differ after 17 with an operand of the other
sign, after a division 0 ÷ 0 with equal signs, and after some tape transfers.

## Sign trigger

| Command | Trigger |
|---|---|
| 01, 03, 26 | Operand sign, 03 reversed. А2 of the result at И5 |
| 04 | One at И2, plus the operand sign. А2 of the result at И5 |
| 02, 17, 37 | Operand sign |
| 10 | Operand sign |
| 20 | Sign bit of the command |
| 05, 06 | Trigger plus multiplier sign at the first shift. А2 of the result at И5 |
| 07 | Divisor sign through tact three. А2 of the result at the end of tact four |
| 11, 12, 13, 14 | Sign of the result |
| 15 | Sign of the count |
| 16, 32 and all control commands | Unchanged (T171 p. 155) |
| Number entry | Sign of the number |
| Tape transfer | Zero (reset by Гр, T105 p. 99) |

17 does not touch S (T129 p. 119). At the end of 06, fig. 8.22 and T105 leave
out the transfer from А2. Wiring 8.63 (A438 p. 189) and fig. 8.33 (A358) include
06, so the trigger follows S.

## Who reads which sign

| Use | Digits inverted when | Sign taken from | Source |
|---|---|---|---|
| Store in 15 and 16 | А1 = 1 | А3 | figs. 8.17, 8.19 (A324, A328), T99 p. 93 |
| Print in 32 | А1 = 1 | А3 | К-33 in fig. 8.19, T99 p. 93 |
| S → R in 04, 06, 12, 13, 14 | А1 = 1 | А1 | fig. 8.17 |
| S → R in 15, tact one | А1 = 1 | see below | fig. 8.17 |
| S → R in 10 | А2 = 1 | operand | fig. 8.17 |
| Count and direction in 11 | А2 = 1 | the number shifted has sign А1 | figs. 8.17, 8.27 (A339) |

**15** compares А2 with А3 first (fig. 8.27, T166–167 pp. 150–151).

- Different: R moves right one place and a one enters at the top. R then
  returns to S, inverted in all 43 places when А1 = 1. The count is +1.
- Equal: the 37 main digits of S rotate left until the top one of the 35 digits
  differs from А1. The gates for the shift pulses do not test for zero, so S
  rotates even when the digits copied to R are all zero (Сп3-29, Сп3-38 and
  К-36 in fig. 8.27). In that case ω is 1, and ω clears the count to −0 in tact
  two (Сп3-39, T120–121 pp. 111–112). This shows only when А1 and S disagree.
  With А1 = 1 and S = +(1 − 2⁻³⁵), S rotates 35 places and 700000000000 is stored.

## Multiplication with zeros

A multiplier digit of zero causes no addition, so a zero multiplier leaves the
sum alone. A zero multiplicand with a negative product sign adds −0, which is
all ones. Added to +0 it gives −0. Added to anything else it changes nothing
(T139–141 pp. 127–129, figs. 8.33–8.34).

| Case | 06 | 05 |
|---|---|---|
| Zero multiplier, any signs | +0 | S unchanged, −0 stays −0 |
| Zero multiplicand, nonzero multiplier, positive product | +0 | S unchanged |
| Zero multiplicand, nonzero multiplier, negative product | −0 | S unchanged, but +0 becomes −0 |

The multiplicand is S in 06 and R in 05. ω is А2 of the result. Yushchenko
gives the same results for 06 (Y213 p. 210). Notes 2б and 2в in Krinitsky
(K23 p. 248) are simplified.

## Division by zero and of zero

No circuit tests the divisor for zero. The ordinary steps run, and additions of
a zero divisor leave the remainder alone (T142–151 pp. 130–138, figs. 8.9, 8.13,
8.18, 8.35–8.39). φ is 1 whenever the divisor is zero.

Each quotient digit is formed after the shift, from the sign digit that the
shift has just moved in (T147 p. 134, fig. 8.13). The first digit is therefore
the overflow digit left by the first subtraction, and the second shift brings
the highest of the 35 digits. The order does not matter for a quotient that
fits, because the two leading digits are then equal. It decides the last two
rows below.

| Case | S | ω | φ | Trigger |
|---|---|---:|---:|---:|
| ±0 ÷ nonzero | +0, whatever the signs | 0 | 0 | 0 |
| 0 ÷ 0, equal signs | sign 0, overflow 1, digits all ones | 1 | 1 | 1 |
| 0 ÷ 0, unequal signs | +0 | 0 | 1 | 0 |
| n ÷ 0, equal signs | sign 0, overflow 1, digits 2³⁵ − n′ | 0 | 1 | 0 |
| n ÷ 0, unequal signs | sign 1, overflow 0, digits n′ − 1 | 1 | 1 | 1 |

n is the magnitude of the dividend as an integer, and n′ is n rounded up to an
even number. For n′ = 2³⁵ both signs give sign 0, overflow 1, digits zero, ω = 0
and trigger 0. Yushchenko confirms the first three rows (Y214 p. 211).

After 0 ÷ 0 with equal signs the last step takes the sign, sets ω and the
trigger from it and then adds all ones without end-around carry. That turns
sign 1 into 0. A store then writes sign 1 and magnitude 0.

The guard digits are then all ones (T151 p. 138). If 05 with a zero factor comes
next, its rounding adds one unit, and S becomes sign 1, overflow 0, digits zero.
The sign and φ are read [before that carry arrives](extra-places.md#the-carry-after-rounding-in-05):
the sign place is still 0 and the overflow place 1. So ω = 0, the sign trigger
is 0 and φ = 1.

## Odd full addresses

Only the third and fourth pulses of a drum access pass, so only the odd half
is used (B244 p. 42, fig. 9.18 at B555, Y216–217 pp. 213–214, K23 notes 4 and 5).

- **Reading** in 01–07, 10, 17 and 26 puts the half in the high half with
  zeros below, as a short odd address does (fig. 8.25 A336).
- **12, 13 and 14** put it in the low half, as a short odd address does.
- **Storing** in 15 and 16 writes the low half of S into the odd half. The even
  half keeps its value (B565 p. 25).

## Odd ends of tape transfers

The end comparison covers eleven address bits. The full flag is not compared.
Full transfers step by two (fig. 9.18, B551 p. 47).

- **Both ends odd.** The transfer ends normally and moves (a₂ − a₁) / 2 + 1 tape
  words, modulo the drum (Y224 p. 221). From tape, the low half of each tape
  word goes to the odd half. To tape, the odd half goes to the high half of the
  tape word with zeros below. S and R collect words in that form. Even halves
  keep their values.
- **Ends of different parity.** The addresses never match and the transfer never
  ends by itself (M141 p. 140). No other end signal was found in the drawings.
  The models refuse such a transfer before it starts.
- **Tape words.** B551 p. 47 describes recording with full addresses only.

## S after a transfer

During a transfer R always goes to S in direct code. The sign goes to the
overflow digit А3, and the sign digit А2 and the guard digits are zero
(T174 p. 157, fig. 8.18 Сп3-15). The trigger is zero. A negative last word
therefore stands in S as overflow with its digits not inverted. A store or
print still gives the word itself.

## Contradictory drawings

- **Rounding.** 04-У-03 writes ones and 04-У-05 zeros (fig. 8.12 A542, wiring
  8.53 A488, T80 p. 77, T140–141 pp. 128–129). Fig. 8.20 (A331) and T102 p. 96
  swap the names. Wiring 8.61 (A433) swaps the source cells, but its lines end
  on the correct pins.
- **Carry.** 12-СЗ-01 feeds the additional adder and 12-СЗ-07 the main one
  (figs. 8.19 and 8.20, wiring 8.61 and 8.62 A435, T102 p. 96). Only the
  addresses printed on fig. 8.21 (A332) are swapped.

## Desk

- **Central + and −.** «−» is a separate contact that feeds the sign input, as
  the 4 of the highest octal digit does (fig. 12.17 B449, wiring 12.57 B397,
  Z12 p. 11). «+» adds nothing. With either sign set, S is negative.
- **Service lamp.** It lights while the bias checking panel moves a bias voltage
  away from nominal (B19 p. 26, Z15–16 pp. 14–15). It has no link to the
  split-step switch. The bias supply is not modelled.
