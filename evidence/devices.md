# Tape drives and operator console

[Operate Ural-1 in DAC](https://ddanila.github.io/dac/ural-1.html)
or run `make quorum-ci`. To inspect the two historical loaders use

```sh
make quorum-replay CASE=build/quorum/replay/zhdanyuk.json
make quorum-replay CASE=build/quorum/replay/load-runnable.json
```

[Scan IDs and editions](../reference/README.md) identify all pages below.
The [console and media notes](https://github.com/ddanila/dac-emulation/blob/2fb9546f/machines/ural1/README.md)
describe the independent C model. Its source is in the pinned
[dac-emulation repository](https://github.com/ddanila/dac-emulation/tree/2fb9546f/machines/ural1).
The external reference uses only the pinned executable and credited media.

## Initial start and output

Zhdanyuk Z18–20 pp. 17–19 and Smolnikov M103 p. 102, M106 p. 105
describe the zone 2 boot. The initial counter shows 0001 and command
00 0002 while seeking. Our C model folds the implied jump into the last
bootstrap write. During the next search PC holds 0004 and РГК shows
01 0003, changing to 00 1723 during input. The second group holds
0010 and reads signed packed decimal data through 7402.

The Zhdanyuk case uses the seven published halves and the documented
halt at 0011. Z13 p. 12 supplies the example −0.937689432, packed as
623355045031. Its placement and the zero padding are editorial. Both
runners stop with PC 0012 and no printing. In the visitor deck the
substitute program divides 91/256 by 7/16 (T50 p. 47), prints
320000000000 and advances the paper. All transferred halves, final
drum cells and printer events agree. See Z8–11 pp. 7–10, M99–101
pp. 98–100 for program listing, print format and accumulator output.

## Magnetic tests and limits

M139–143 pp. 138–142 and K34 p. 258 cover the three-line group,
inclusive endpoints and recording. The M142–143 hardware fault could
issue a false addition at the end of full transfers. Use corrected
behavior. Full transfers with two odd ends move
[odd halves only](signs-and-odd-addresses.md#odd-ends-of-tape-transfers).
The recording limit retains its
[registered qualification](../reference/discrepancies.csv).

The two generated recorders each write 21 zones byte for byte, using
the printed and corrected variants from the [credited decks](../NOTICE.md).
Replacement commits only at the end of a zone. In the four-tact interruption
test C has staged four halves and EMURAL two. Both preserve the old zone.
A protected mount stops without changes. Missing zones return a media error.
The small public round trip records operands in 0011 and reads them back.
A second deck uses only playback.

The repaired Smolnikov loader (M262–263 pp. 261–262) uses labelled
substitute application and decimal data from the [library](../library/magnetic.md). The
printed library stops at 3722 with −0. The runnable variant passes 3720
with +0 and ends at 3731. Both models reproduce all 96 converted values
within two units of 2⁻³⁵ of their exact rational inputs. The separate
application prints 160342031701 and 101103000614 in both runners.

**Product rounding.** Input transfers agree. Six converted
words beginning at half addresses 1526, 1564, 1620, 1646, 1706 and 1760
differ by two low units each. The independent 43-bit end-around sum of
4000–7774, including the six extra bits, reproduces each machine's own
result at 7776. C reports 046045674322 and EMURAL reports 046045674306.
The application also differs at 1121. The [exact observations](disagreements.json)
are regression checks. The shift order follows T139 p. 127.

The [six conversion fixtures](conversions.json) isolate the first different
**completed** accumulator results in standalone M264–267 conversions.
Load the routine at 1200. For 1526, 1564 and 1706 the first difference
occurs at 1222 (06, tact 86). For 1620, 1646 and 1760 it occurs at
1225 (05, tact 89). The 1564 and 1706 projections share operands.
In each projection C, RTL and Rattle give one low unit less than EMURAL.
Doubling at 1227 makes the difference two. This comparison excludes the
transient division remainders described in the [arithmetic notes](README.md).
Substituting one exact rounding in the C core removes every difference in
the three library runs. The [timing audit](timing.md) explains the retained
guard positions. These are documented splits.

## Observation boundary

Protocol 2 embeds the input deck, optional tape, ordered resume addresses,
write permission, limits and both observations in every device replay.
The comparator checks ordered zone selections, data halves, commits,
halts, final PC and R, printer events, full drum and exported medium.
Each field counts once per case. The first difference is the first
differing compared field in report order. Instructions inside the
library are outside this comparison. Device cases never add four-way
arithmetic coverage. Search scheduling differs between runners, so the
logical tact totals are recorded separately. No motor speed is inferred.

## DAC publication

With Emscripten on PATH (tested with 4.0.23) run `make exhibit`.
Copy the files listed in `build/media/manifest.json` and that manifest
to DAC's `public/ural-1/`. Copy `build/visitor.json` to
`tests/ural-native.json` there and run `npx playwright test tests/ural.spec.js`.
Only the C executable is delivered to visitors. The browser worker advances
bounded batches and sends snapshots to an original vector drawing.

Open [Smolnikov’s desk](https://ddanila.github.io/dac/ural-1.html?console=1957)
or choose **Console** to switch views while retaining the machine, paper,
media, switch settings and pending keyboard digits. The 1959 view opens
by default. Z23 fig. 1 provides control locations and Z22 fig. 6 the lamp functions.
The 1959 console photographs in the research checkout show a missing
S lamp at position 17 and a missing drum-heater lens. Both are drawn.
The surviving heater caption takes the place of the figure's punch lamp.
Its nameplate is simplified.

The **1957** view uses Smolnikov (1961) II.7–8, M329–330, including
the illustrated nameplate date and number. The colour view draws the
plate as an original vector after the owner's photograph of a surviving
brass plate, 1957 г., № 004, whose wording matches II.8. The «Урал» script
and the САМ monogram are outlines redrawn over the straightened photograph.
The capitals are constructed on the plate's measured grid from stems, bars
and rounded bowls, because no available typeface matched the arched А and Л.
The drawing keeps the book's № 009. The photograph is not published.
See the [plate inventory,
desk replay and errata](../reference/transcriptions.md#m94104-and-m329331--smolnikov-1961).
Both views share one C core. The 1957 magnetic lamp combines recording
and playback. Perforation replaces the heater and follows punched output.
Both φ switches can be set. Block overrides stop until released, and
both off means skip (M97–98 pp. 96–97). The 1959 selector displays the
effective response. Program I and II select mutually exclusive listing
modes. Press the active switch again to turn listing off.
The auxiliary strip houses the split-step, printer decimal, perforation and
group controls outside II.8. The service lamp belongs to the bias checking
panel (B19 p. 26, Z15–16 pp. 14–15), which is not modelled, so it stays dark.
The centre «−» key sets the sign, as the 4 of the high octal digit does, and
«+» adds nothing ([sources](signs-and-odd-addresses.md#desk)). Paint, dimensions
and key colours are reconstruction choices for these monochrome plates.

Heating of the drum and transport mechanics are illustrative. The two
erase buttons latch for keyboard access. Modern single-tact debugging can enter a group, whereas the
historical single-step key cannot (Z5–6 pp. 4–5). Split normalization
does not emulate the undocumented incorrect numerical result. See the
[operator notes](../reference/manuals.md) for additional differences.

### Voltmeter, power and clock

The page models these parts, the C core does not. B is volume III of the
technical description.

**Voltmeter.** It measures AC and the anode supply through two switches of 12
positions (B5 p. 5, B25–26 pp. 28–30, Z4 p. 3). Fig. 14.21 (B27) gives the wiring
of the left switch:

| ПI | Measures | Shown |
|---|---|---:|
| 1–3 | phase voltage after the stabiliser | 127 V |
| 4–6 | line voltage after the stabiliser | 220 V |
| 7–9 | line voltage of the mains | 220 V |
| 10–12 | one of the 36 contacts of ПII | 140 V |

B7 p. 8 names the same three AC groups. The mains wires leave after the main
contactor (fig. 14.3, B7 p. 9), so every position reads zero with Сеть off.
The needle shows nominal values. A ВСД-60 rectifier gives 120–160 V (B25 p. 28)
and about 140 V at its load of 0.4 A (fig. 14.10, B13 p. 20). Fig. 14.21 marks the
range as 300 V. Z23 fig. 1 draws a scale to 60, read here as fives.

**Power buttons.** Сеть closes the main contactor and Накал the heaters. The bias
follows by itself after 2–3 minutes. Анод is blocked without heaters or bias
(B9 p. 12, B25 p. 28), and losing the bias drops it (B38). A red lamp confirms each
step (B6 p. 6). The initial reset is needed after switching on (B431), and the
page does it. The page keeps the other registers, whose real state would be random.

**Clock.** It has a seconds hand and serves to time a program (Z16 p. 15). It
shows the local time of the visitor. Photographs of the
[Polytechnic Museum machine](https://commons.wikimedia.org/wiki/File:Ural-1_Indicators.jpg)
of 1959 and the one in the
[Cryptography Museum](https://commons.wikimedia.org/wiki/File:Ural-1_computer_in_the_Cryptography_Museum_in_Moscow.jpg)
show the same clock. It has running seconds in the centre, a dial marked
СЕКУНДОМЕР with two hands, a red left knob and a right knob with an arrow.
The dial and knobs match a group of technical clocks built on the АЧС-1 movement
in Chelyabinsk: the [123ЧС](https://zapadpribor.com/123-chs/), the
[59ЧП](https://zapadpribor.com/59-chp/), which also switches external circuits,
and the [61ЧП](https://zapadpribor.com/61-chp/) in a different case.

The older [АЧХ](https://ltl-man.wixsite.com/hour-x/post/%D0%B0%D1%87%D1%85-%D0%B0%D0%B2%D0%B8%D0%B0%D1%86%D0%B8%D0%BE%D0%BD%D0%BD%D1%8B%D0%B5-%D1%87%D0%B0%D1%81%D1%8B-%D1%85%D1%80%D0%BE%D0%BD%D0%BE%D0%B3%D1%80%D0%B0%D1%84)
looks similar, but its central hand belongs to the stopwatch and its small dial
is numbered counterclockwise. The small dials in both photographs and in
fig. II.7 (M329) are numbered clockwise.

| Control of the 123ЧС | Action | On the page |
|---|---|---|
| Red knob, turned | winds the clock | not modelled |
| Red knob, pulled out and turned | sets the hands | yes |
| ПУСК knob, pressed | starts, stops, then zeroes the stopwatch | yes |
| ПУСК knob, turned | brakes or starts the whole clock | yes |

The [description of the 123ЧС](https://www.drive2.ru/l/8387000/) gives these
actions. The direction, clockwise to stop, comes from the related
[АЧС-1](https://poznayka.org/s43025t1.html), which adds a flight-time dial. The
Strela computer has an АЧС-1 on its
[central console](https://polymus.ru/collection/detail/panel-tsentralnogo-pulta-upravleniya-evm-strela).
The stopwatch counts to 60 minutes.

**Open.** The type of the clock is `unresolved`. The front does not separate the
models of this group. No photograph shows the marking on the back, and no source
found dates these names to the 1950s. Sellers and collectors also disagree on
which numbers have a stopwatch. Fig. II.7 (M329) draws the same three central hands and
two knobs, with a simpler small dial. The 1957 views keep that dial and assume
the same mechanism. The list that names the 36 contacts of ПII is missing. The racks hold
27 numbered rectifiers (fig. 14.22, B28–29), so some contacts must measure something
else. All show 140 V as an estimate. In position 6 the drawing has no link
to the third phase, although positions 4 and 5 have theirs. It is read as
an omission.
