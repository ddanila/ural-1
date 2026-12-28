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
| A zone number takes three cells on punched tape and ten sprocket holes, five cells, on magnetic tape. | B261 p. 72, B500 p. 107 |
| On punched tape two empty cells follow the zone number. | B357 p. 248 |
| On magnetic tape a start punch follows the number after 11 sprocket holes. The СЛ signals begin there, and the first word is written after the second one. | B500 p. 107, B489 p. 123, fig. 13.9 at B378 |
| About 60 sprocket holes, 30 cells, should separate zones on magnetic tape. | B500 p. 107 |
| 10–15 empty cells should separate zones on punched tape. The next zone is then found in fractions of a second. Zhdanyuk asks for about 20. | B261 p. 72, Z18 p. 17 |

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
B487 p. 125). Fig. 13.8 and these pages fix the registers:

- **S** normally holds the last word. The wait for У5 can exceed one tape
  period, and then the next word has already replaced it.
- **R** holds the rows of the next word that arrived before У5. It is zero
  when the transfer uses up its zone, because blank tape follows.
- **After a recording**, reading goes on to a₂+4 (B370 p. 259, B371 p. 257).
  S normally holds the word from a₂+2 and R the word from a₂+4.

The tape stops at the next И6. One idle tact follows for the third line of
the command (B370 p. 259).

## Starting and stopping a tape

No source found gives these times as numbers. An American delegation that
visited the Penza factory in 1959 lists start/stop of the magnetic tape as
"Milliseconds", against "Seconds" for BESM-II and Strela
([RM-2541](#reports-from-outside-the-manuals), table 3, p. 135). The books
describe the drive, and the times can be estimated from it:

| Fact | Sources |
|---|---|
| The punched tape is driven by a DC motor СЛ-569К and a sprocket with 16 teeth on one axis. The magnetic drive is built the same way in principle. | B272 p. 92, B484 p. 129 |
| The motor is switched on through two relays, with no resistor in series with the armature. The punched tape has 110 V on the armature and 65 V on the field, the magnetic tape the reverse. | B507 p. 97, fig. 10.12 at B274, B483 p. 131 |
| When it is switched off, the armature feeds the solenoid of a brake that clamps the roll. The motor stops "at once". | B507 p. 97, B510 p. 93 |
| At the start of an access the motor is slow and the pulses have long edges. | B295 p. 136 |
| СЛ-569К: 110 V, 36 W, 850–1050 rpm, armature 40 Ω, 0.29 H and 2.7·10⁻⁴ kg·m² | [course table](https://studfile.net/preview/9826568/), [second source](https://vunivere.ru/work49243) |

At 13 ms a word the motor turns at 1154 rpm for punched tape and 577 rpm for
magnetic tape. `tools/tape_drive.py` finds the load from that speed and gives these ranges, assuming the same motor in both drives:

| Tape, up to 50 m | Time lost in starting | Words passed while stopping |
|---|---:|---:|
| Punched | 23–85 ms, 2–7 words | 1–4 |
| Magnetic | 17–32 ms, 1–3 words | 1–3 |

**The core uses round values near the middle of these ranges:** 50 ms and two
words for punched tape, 25 ms and two words for magnetic tape. They are
estimates, not readings. The runner changes them with `--tape-lag` and
`--tape-coast`. The core lets a tape stand still for the lost time and then
moves it at full speed. It counts the full start and stop even when one
transfer follows another at once.

The sum for punched tape is 3–11 words, which fits the gap of 10–15 that
the designers asked for. The ranges come from the unknown field flux and
solenoid resistance. The relays add an unknown delay, and the clamp shortens
the stop.

**The starting position has no fixed value.** The operator may run the tape
with the switch «Якорь» and stop it anywhere, as long as the mark on the
sprocket meets a marker hole (Z18 p. 17). A zone number must not stand
directly before the reader (B512 p. 91). The core therefore puts the default
position in the middle of the gap before the first zone. B491 p. 121 also says that the tape
can stand anywhere before an access. It is an input of each run.

## Printing

The machine goes on while a line is printed. A second print command waits in
whole tacts until the first line is finished (B328 p. 190, B329 p. 192). The
printer makes 100 lines a minute and the punch 150, both ±10% (Y198 p. 195).

## Reports from outside the manuals

These sources describe real machines but were not used to set any value.

| Source | What it gives | Compared with the core |
|---|---|---|
| W. H. Ware (ed.), [Soviet Computer Technology – 1959](https://www.rand.org/pubs/research_memoranda/RM2541.html), RAND RM-2541, pp. 73, 131, 135 | Magnetic tape 0.75 m/s and 104 words a metre, punched tape 1½ m/s and 50 numbers a metre, both 75 numbers a second. Closed loops. Printer 100 lines a minute | 104 words a metre at 0.75 m/s is 12.8 ms a word, 50 numbers a metre at 1½ m/s is 13.3 ms. The core uses 13 ms |
| А. И. Шабанова, Труды ЦНИИГАиК 145, Геодезиздат, 1962, p. 78 | A table of normalized spherical functions for one latitude takes 0.3, 1.2 and 4.3 minutes for order 3, 8 and 16 | See below |
| F. Charamza, [geodetic program](https://archive.org/details/DTIC_ADA363512), Prague, 1961, PDF p. 17 | The second main problem over 1000 km takes about 4 minutes and the first about 3 | Not compared, the program is not printed |
| [Film of a school's Ural-1](https://www.youtube.com/watch?v=WpCA1LylZu4), Leningrad, dated 1966 by the uploader | The type bars of the printer fall every 13.8 frames, 104–109 lines a minute if the film runs at 24–25 frames a second. No tape starts or stops in view | 100 lines a minute, inside the ±10% of Y198. The frame rate of the original film is unknown |

**Shabanova's times fit 100 tacts a second.** Order n needs (n+1)(n+2)/2
values, so 10, 45 and 153. Each general value takes two square roots by formula (2).
Smolnikov's [fixed-point root](../library/sqrt.oct) takes 56 tacts in the core
for each of the 513 arguments tried. If that routine was used, the roots
take 15,176 of the 25,800 tacts at order 16. This leaves 69 ± 2 tacts a
value for the rest at order 16 and 72 ± 7 at order 8. The program itself is
not printed, so this shows that the times are plausible, not that the
tact counts are exact.

**The film also shows the console lamps for about 4.5 seconds.**

- The command counter can be read. The machine repeats one loop from 0217 to
  0263, and the lamps repeat every 11.75 frames. The camera shake does not
  repeat, so the footage itself is not looped.
- At 24–25 frames a second one pass takes 0.47–0.49 s, or 47–49 tacts of 10 ms.
  This number is not confirmed: fits of the lamp pattern allow 44 to 69 tacts.
- The pattern suggests one command and then six equal groups of six, with
  one or two commands of each group skipped.
- Many lamps of S and R can be read too, but a frame blurs several tacts. The
  program has not been identified and no register value was compared with the core.

## Checks and results

`make clock` replays all 489 stages of the [historical jobs](workloads.md) on
C at eight settings. They cover the slowest and fastest tape, four starting
positions and the ranges of the estimated start and stop times. It adds 500 random programs with magnetic tape. The
Python model recomputes the times, S and R of each transfer from the logged
inputs. Both agree on all 88,138 transfers, and the
tape position after each transfer fits the next one. The model was written separately
from the core, but from the same reading of the books. The check also
requires that each of 26 deliberate faults is detected.

**No historical job depends on tape speed, starting position or the
estimates.** Results, registers, printing, drum and recorded tapes are the
same at all eight settings.
With the defaults 725 of the 10,644 transfers end with S already cleared by
blank tape, and R is always zero.

| Job | Tacts only | Machine time | Fastest – slowest tape |
|---|---:|---:|---:|
| Square root routine, three loading paths | 12 s | 16 s | 15 s – 17 s |
| ПП-Урал-Эра demo, translation and three runs | 90 s | 112 s | 106 s – 120 s |
| Production planning | 167 s | 206 s | 199 s – 214 s |
| Linear programming | 3 h 16 min | 3 h 23 min | 3 h 22 min – 3 h 23 min |

"Tacts only" counts 10 ms for each tact of the core. The difference is tape
search, starting the tapes, the longer tape cells and printing. Each stage
starts at the default position of its tapes.

## What the model assumes

S and R after some transfers must have differed between runs of the real machine,
because tape and drum drift. The core gives the result for a stated cell time
and starting position. The defaults are 13 ms and a gap before the first zone. Both
are settings.

The sources do not fix these points, and the core uses the value shown:

| Point | Value used |
|---|---|
| Time lost in starting a tape | 50 ms punched, 25 ms magnetic, [estimated](#starting-and-stopping-a-tape) |
| Words passed while stopping | 2 on both tapes, [estimated](#starting-and-stopping-a-tape) |
| Empty cells between zones | 15 punched, the upper value of the book, and 30 magnetic |
| Empty cells from the magnetic zone number to the first word | 7: 5.5 to the start punch, then 1.5 to 2 until the second СЛ |
| Edge of СЛ that starts the 300 µs delay | the leading edge, measured on figs. 13.8 and 13.9 |
| Time of the spacing command | one printed line |
| First СЛ that carries a word from magnetic tape | the third, as drawn in fig. 13.9. B372 p. 255 says the fourth, although its first word enters R after the second |

The register rows `group-registers` and `tape-timing` keep these open.
