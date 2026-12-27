# Machine time and tape transfers

The C core keeps the elapsed time of the machine in nanoseconds. It follows
the drum, both tapes and the printer, and leaves S and R after a transfer as
the circuits would. This page gives the rules and their sources.
T is volume II and B is volume III of the technical description, with
one-based PDF pages. Rattle, RTL and EMURAL have no clock, so an
[independent Python model](../quorum/clock.py) checks these rules.

## The drum turn

One tact is one turn of the drum, 10 ms at 6000 rpm (B55 p. 48, Y198 p. 195).
Fig. 7.2 (T14) gives its parts, and they add up to exactly 10,000 µs.

| Part of the turn | Time |
|---|---|
| End of И6, where a tact begins | 0 |
| First zone of 512 drum positions | from 338 µs, for 1873 µs |
| Gap between two zones | 28 µs |
| С4 pulse | 18 µs before each zone |
| Wide gap after the fourth zone, to the end of the tact | 2086 µs |
| С53 pulses | 50 intervals of 190 µs, one of 200 and two of 150 |

One drum position therefore takes 3.66 µs. The block that hides a fetch after
a store lasts "about 100 µs" (B399 p. 227), which is 27.3 positions. This
supports the limit of 27 in the [store rule](control-and-drum.md), although
the 100 µs itself stays approximate.

## The tapes

| Fact | Sources |
|---|---|
| Both tapes run at 4500 numbers a minute, ±10%. The books use a period of 13 ms a number. | Y198 p. 195, B489 p. 123, B520 |
| The tape is not locked to the drum. | B229 p. 16 |
| A punched number has four rows, and a magnetic one has twelve. | B265 p. 80, B286 p. 118 |
| Two empty cells follow the zone number. | B357 p. 248, B372 p. 254 |
| 10–15 empty cells should separate zones on punched tape. | B261 p. 73 |

A signal СЛ marks each number. At СЛ the accumulator takes the finished word
from R, and R is cleared for the rows of the next one (B379 p. 247, fig. 13.8
at B380). The first СЛ moves the old R to S and the second clears both. The
third brings the first number.

After a delay of 300 µs the drum writes the word in four zones, starting with
whichever comes first (B242 p. 38). The address then changes at the next С4
pulse (B241 p. 36).

## The end of a transfer

After the last word, that С4 pulse gives the signal У5 (B420 p. 199, B370
p. 259). It stops the СЛ signals and closes the tape inputs (B352 p. 238,
B489 p. 125). Fig. 13.8 and these pages fix the registers:

- **S** normally holds the last word. The wait for У5 can exceed one tape
  period, and then the next word has already replaced it.
- **R** holds the rows of the next word that arrived before У5. It is zero
  when the transfer uses up its zone, because blank tape follows.
- **After a recording**, reading goes on to a₂+4 (B370 p. 259, B371 p. 257).
  S normally holds the word from a₂+2 and R the word from a₂+4.

The tape stops at the next И6. One idle tact follows for the third line of
the command (B370 p. 259).

## Printing

The machine goes on while a line is printed. A second print command waits in
whole tacts until the first line is finished (B328 p. 190, B329 p. 192). The
printer makes 100 lines a minute and the punch 150, both ±10% (Y198 p. 195).

## Checks and results

`make clock` replays all 489 stages of the [historical jobs](workloads.md) on
C at six settings, from the slowest tape to the fastest and from four
starting positions. It adds 500 random programs with magnetic tape. The
Python model recomputes the times, S and R of each transfer from the logged
inputs. Both agree on all 66,842 transfers. The model was written separately
from the core, but from the same reading of the books. The check also
requires that each of 16 deliberate faults is detected.

**No historical job depends on tape speed or starting position.** Results,
registers, printing, drum and recorded tapes are the same at all six settings.
At nominal speed 905 of the 10,644 transfers end with S already cleared by
blank tape, and R is always zero.

| Job | Tacts only | Machine time | Fastest – slowest tape |
|---|---:|---:|---:|
| Square root routine, three loading paths | 12 s | 15 s | 14 s – 16 s |
| ПП-Урал-Эра demo, translation and three runs | 90 s | 109 s | 103 s – 117 s |
| Production planning | 167 s | 204 s | 197 s – 212 s |
| Linear programming | 3 h 15 min | 3 h 20 min | 3 h 20 min – 3 h 21 min |

"Tacts only" counts 10 ms for each tact of the core. The difference is tape
search, the longer tape cells and printing. Each stage starts at the
beginning of its tapes.

## What the model assumes

S and R after some transfers must have differed between runs of the real machine,
because tape and drum drift. The core gives the result for a stated cell time
and starting position. The defaults are 13 ms and the start of the tape. Both
are settings.

The books do not give these points, and the core uses the value shown:

| Point | Value used |
|---|---|
| Time to start and stop a tape | zero |
| Empty cells between zones | 15, on both tapes |
| Edge of СЛ that starts the 300 µs delay | the leading edge, measured on fig. 13.8 |
| Time of the spacing command | one printed line |
| First СЛ that carries a word from magnetic tape | the third, as on punched tape; B372 p. 255 says the fourth in one place |

The register rows `group-registers` and `tape-timing` keep these open.
