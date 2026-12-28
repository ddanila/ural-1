# A real machine on film

A [film of a school's Ural-1](https://www.youtube.com/watch?v=WpCA1LylZu4) in
Leningrad, dated 1966 by the uploader, shows the console lamps for about 4.5
seconds. This page says what can be read from them and how it compares with
the C core. T is volume II and B is volume III of the technical description,
with one-based PDF pages. The film and its frames are not stored here, because
the reuse rights are unclear.

**The machine runs a division test.** One pass of its loop makes six
divisions, checks each and starts again. The lamps repeat over the seven
passes that could be measured, so no check failed. The core runs the
[rebuilt loop](../examples/film/README.md) with the same tacts, the same quotient digits
where the film shows them, and an overflow in the same division.

## How the lamps were read

82 frames were aligned to remove the camera shake, and the brightness of each
lamp was measured in every frame. A frame gathers light for about 1.9 tacts,
so it blurs neighbouring tacts. The passes fall on different parts of a frame,
which allows times finer than one frame to be fitted.

Digits 34–11 of S and R can be measured. Digit 35 lies on the edge of the
picture, and the sign and digits 10–1 are outside it. In R, lamps 21, 17 and
15–11 are too weak or noisy to trust.

## Timing

The lamps repeat every 11.745 frames. The free fit of the counter gives these
durations in one group:

| Counter | a | a+1 | a+2 | a+3 | a+4 | a+5 |
|---|---:|---:|---:|---:|---:|---:|
| Frames | 0.910 | 0.263 | 0.233 | 0.018 | 0.225 | 0.242 |
| Tacts | 4 | 1 | 1 | 0 | 1 | 1 |

- **07 takes four tacts** and the other commands one, as in the core.
- Six groups of 8 tacts and two more tacts make a loop of **50 tacts**. At
  10 ms a tact the film runs at 23.5 frames a second.
- At that speed the printer in the same film makes 102 lines a minute. The
  books say 100 ±10% (Y198 p. 195).
- The groups start at 0220, 0226, 0234, 0242, 0250 and 0256. The counter shows
  the address after 07 for its four tacts (B321 p. 178, B322 p. 180).
- Address a+3 never appears. A jump that is taken puts its target in the
  counter at И1 (B313 p. 166), so one command is skipped in each group.

## The six divisions

R shows the divisor during 07 and then the number compared with the quotient.
S shows the dividend before the division. Octal words below have the sign and
35 digits.

| Group | Dividend | Divisor | Quotient in the core | Digits lit on the film in the number compared |
|---|---|---|---|---|
| 0 | 040400400000 | 200000000000 | 101001000000 | 34 28 19 |
| 1 | 120000000000 | 312305410000 | 145142603267 | 34 33 30 28 25 24 20 18 |
| 2 | 500000000000 | 777777777777 | 100000000000 | 34 |
| 3 | 542731060000 | 756050010000 | 152275640223 | 34 33 31 29 26 24 23 22 19 18 |
| 4 | 340000000000 | 261344250000 | 103123432613, φ | 34 29 28 25 23 20 19 18 |
| 5 | 000203044000 | 000406110000 | 200000000000 | none |

**All 17 digits that can be compared agree in each group.** These are digits
34–16 without 21 and 17. Group 4 overflows, and the program expects the digits
the core leaves in S.

The dividends are read from S, where digits 34–11 are clear. A negative number
appears there with its digits inverted. Some digits are not on the film and
were filled in:

- Digit 35 in every group, from the size of the quotient.
- In the divisors, digit 21 of group 1, digits 21, 17 and 15 of group 4, and
  digits 21 and 16 of group 5. They were chosen to fit the quotient. Other
  choices in the weak lamps fit too, so the last places are not certain.
- The minus signs of the divisors in groups 2 and 3. The model of S
  [below](#inside-a-division) fits better with them, 83% against 79% without the one
  in group 3 and 81% without the one in group 2.
- Digits 10–1 are taken as zero, and as ones in the divisor of group 2.

Groups 0 and 3 match with digit 35 alone filled in. The filled digits leave
some freedom, so the match was tested against chance: the search over the weak
lamps was repeated with 200 random numbers in place of the number compared, for
each of groups 0, 1, 3 and 4. None matched as well. Group 5 is weak evidence,
because its quotient ½ lies in digit 35.

## Inside a division

The changing remainders in tacts two and three were not used to read any
digit. The core's S, blurred like a frame, explains 83% of the brightness
changes of the 24 lamps of S. Five switching times and the brightness of each
lamp were fitted. With the lamp brightness taken from one half of the frames,
the other half gives 81% and 84%.

Giving every group the remainders of another one lowers this to 70% at best,
over all 265 ways to do so. Swapping a single group is a weaker test: for
groups 0, 1, 3 and 4 some other group's remainders fit as well as their own.
So the film supports the remainders as a whole, not each step.

**The core's own lamp times fit better.** The core can also give the time each
lamp is lit within a tact, from the pulse times in the books. Blurred like a
frame and with only the brightness of each lamp fitted, this explains 86% of
the changes of the 24 lamps of S, 89% for the 17 readable lamps of R and 97%
for φ. The times of the frames come from the counter lamps alone. Moved by one tact in either direction, S falls to 55% or less.

## The φ lamp

| Group | φ lit on the film, in tacts from the start of 07 |
|---|---|
| 2 and 3 | 0 to 1 |
| 4 | about 1 to 4 |
| 0, 1 and 5 | not lit |

These intervals explain 97.6% of the changes of the lamp.

- **Group 4** is the overflow. The core sets φ at the end of tact one and
  keeps it to the end of 07.
- **Groups 2 and 3** have a negative dividend and no overflow. И2 copies the
  sign of the dividend into the φ trigger, and И5 adds the inverted sign of the
  difference (T142 p. 130). The lamp must therefore light for the first tact.
- No command is skipped after group 4, so the switch «Блокировка φ» was on
  (B450 p. 171).

**The lamp goes out by itself, so it shows φ of the arithmetic unit.** The
books say the same: it is lit for one tact in automatic work (M97 p. 96), and
the signal comes straight from the unit (B345 p. 224). A separate trigger
remembers an overflow until «Сброс φ» is pressed. Its neon is on the cell in the
third rack, and it is not set while φ is blocked (M98 p. 97). Zhdanyuk
describes only this trigger (Z8 p. 7).

After a command of one tact the drawings light φ only from И5 to the next И1,
about 0.2 ms (fig. 8.9 at T76, fig. 12.16 at B451), while M97 says one tact. The
core follows the drawings. The film has no such overflow.

## Lamps that stay dark

The command register and ω look almost dark while the machine runs. The
register holds a command only from И3 to the clearing after И2 of the next
tact (B312 p. 164). ω lasts from И5 to the next И1 (B313 p. 166). Both are
short parts of a tact. 07 holds its command for three tacts, and the lamps
then show digits 2 and 3 of the operation. Lamp 1 of the operation is very
faint, and the address digits cannot be read.

## The other models

C, RTL and Rattle agree in every tact of all six divisions. EMURAL reaches the
same quotients with other remainders in S. It also sets φ only at the end of 07
and keeps it afterwards. The film shows φ lit from the end of tact one to the
end of 07, as T142 describes. The [quorum](README.md) runs each division as
`film-division-1` to `film-division-6` and one pass of the loop as `film-loop`.
Their expected quotients come from exact fractions.

## What remains open

- **The commands other than 07.** The rebuilt loop loads with 02, compares with
  14, goes to a stop with 21 if the numbers differ, and jumps over the stop
  with 22. This fits the lamps, but the film does not show these codes. S is
  dark after the comparison, so it is not 03, which would leave −0 and light
  all of S. The ω lamp is dark during the jump (−19 ± 10 on a scale where φ
  gives about 740). A jump with 21 on ω = 1 would light it for that tact, if
  the lamp worked, so 22 is the better reading.
- The addresses of the numbers, and the command in the skipped cell.
- The film cannot test the last ten digits, so it says nothing about rounding.

`make clock` runs the loop on the core and checks the counter, the length, the
quotient digits and φ against the values above. The register row
`film-program` keeps the open part.
