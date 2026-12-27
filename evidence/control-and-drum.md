# Control unit and drum against the emulators

Volume III of the technical description explains the drum (chapter 9), the
control unit (chapter 12) and tape transfers (chapter 13). This page turns
them into rules for the models and lists what stays open.
B is the second file in the [source register](../reference/README.md), with
one-based PDF pages. Printed pages are from volume III. The C core follows
every rule below. Rattle and RTL work at instruction boundaries, so they
cover the loop counter and leave out the extra tacts. EMURAL has neither.

## Rules for the models

K is the address of the running command. Numbers in the rules are octal,
except distances and times. The next command is fetched while
the current one runs. The counter holds the address of the command in the
command register. A tact is idle when the decoder is empty.

| Rule | Sources |
|---|---|
| **30 takes two tacts.** The first puts the modifier in the command register and holds the counter at K+1. A negative modifier has its 17 number bits inverted. The second fetches the command from K+1 and adds it. The decoder holds 30 throughout. | T11 p. 11, B445 p. 175, B443 p. 177, fig. 12.22 (B444) |
| **A command skipped after φ or 23 takes one idle tact.** The running command ends with the counter at K+2 and the skipped command in the register. During the idle tact the command from K+2 is fetched. | B315 p. 168, B450 p. 171, fig. 12.16 (B451), M98 p. 97 |
| **A stop on φ follows that idle tact.** The counter and register then show K+2 and its command, with the decoder empty. | Z7 p. 6, M98 p. 97 |
| **A store shortly before the next command passes the heads repeats the fetch.** The store ends with the counter at K+1 and the register cleared. The same command is fetched again in one idle tact. This applies to 16 and to the second tact of 15, not to tape transfers. | B323 p. 182, B324 p. 184, fig. 12.28 (B436), M128–129 pp. 127–128 |
| **The loop counter clears when its eleven count bits reach 3777.** This happens in the tact of the 24 or 25 that produces the value. All twelve bits become zero and indexing ends. The 24 that makes the last step still jumps. A later 24 falls through until the next 25. | B433 p. 187, B326 p. 188 |

An idle tact changes neither S, R, ω nor the drum. The console button for one
tact completes 30, 07 and 15 (B443 p. 177, Z5–6 pp. 4–5). Each idle tact
needs its own press.

### Which stores repeat a fetch

Let d be the position of the stored address minus that of the fetched command,
where position is bits 2–10 of the address (`address >> 1 & 511`). The
low bit and the drum half do not matter. The fetch repeats when d is from 0
to 27, or −491 or less.

A write disturbs the read amplifiers for 50–70 µs. The circuit blocks fetches
for about 100 µs (B399 p. 227). Drum positions pass 3.66 µs apart (T14 fig. 7.2),
so 27 positions are affected. Address counters count up to overflow (B227 p. 12),
so higher addresses pass first and 1776 comes earliest (B570 p. 15).
The limit of 27 is as exact as the approximate 100 µs. K23 p. 248 warns of
an extra revolution up to 100₈ half cells, or 32 positions, after the store.
It says "may", so the circuit time decides.
Fig. 12.28 agrees with it: storing in 0110 repeats the fetch from 0100, and
storing in 0200 does not disturb the fetch from 0101.
M128 p. 127 gives 30–50 µs for the disturbance and advises placing working
cells below the commands that store in them, which agrees with the direction.
A store late in one group of rows also disturbs the start of the next, which
gives the second range. That range, and the unused low bit, are inferences
from fig. 12.27 (B437).

### How the tacts are checked

[`tacts.py`](../quorum/tacts.py) derives the expected tacts of each
instruction from these rules and rejects a C trace that differs. It then
removes the extra tacts, so that C can be compared with EMURAL. The
[C proof](../formal/c/README.md) covers 30 and both kinds of skip for every
starting state the machine can reach. Repeated fetches are checked by
`tacts.py` only.

| Program | Tacts | Repeated fetches | Uses of 30 | Without either |
|---|---:|---:|---:|---:|
| Euler integration | 63,034 | 4,528 | 0 | 58,506 |
| ПФК with log32 | 592 | 27 | 73 | 492 |
| Sparse product | 142 | 10 | 15 | 117 |
| log32 at 1200, two arguments | 83 | 0 | 2 | 81 |

Over the 105 [historical jobs](workloads.md) the total rises by 6.6%. The
median job takes 5.9% longer and the slowest 21%. Results do not change.

### Tact counts in Smolnikov

Smolnikov gives 30 one tact, in his general rule (M115 p. 114) and in two
program totals (M152 p. 151, M160 p. 159). His counts also leave out repeated
fetches, although he describes them on M128. We follow the circuit
description. Volume II lists 30 among the operations longer than a tact (T11
p. 11), and fig. 12.22 shows the decoder holding it for two.

## What stays open

- **S and R after a transfer** (`group-registers`). Every number passes
  through R and S, so the old values are lost and the programmer must clear S
  first (B357 p. 248, B367 p. 261). The C core derives both from
  [machine time](clock.md). Some values depend on tape speed and starting
  position, which varied on the real machine. Rattle, RTL and EMURAL keep the
  old S and R.
- **Display at a stop on φ** (`phi-stop-register`). Zhdanyuk Z7 p. 6 and the
  worked example in M98 p. 97 show the command from K+2 in the register. The
  description shows the skipped command from K+1 (B450 p. 171, fig. 12.16).
  The models follow the two manuals.
- **Tact after a transfer.** The machine spends one more tact on the third
  line, even with the repair in M143. The elapsed time includes it. The tact
  count keeps its logical schedule for transfers and does not.

## What the description settles

- **Odd full addresses.** Only the third and fourth read or write pulses pass,
  so only the odd half is used (B244 p. 42 and fig. 9.18, B555). A read puts
  it in the high half of R, because the intake counter starts from the first
  pulse (volume II fig. 8.25, A336). A store writes the low half of S, because
  the output counter is not reset for a full address (B565 p. 25). EMURAL
  stores both halves, as `odd-full-store` in
  [its regression test](../tests/accuracy.py) records.
- **Odd full tape transfers.** The end comparison covers eleven address bits
  including the lowest (fig. 9.18), and full transfers step by two. With both
  ends odd, only odd halves are transferred, as Y224 p. 221 says. With ends of
  different parity the addresses never match, as M141 p. 140 warns. The two
  books describe different cases. C carries out the first and refuses the
  second. [All rules](signs-and-odd-addresses.md).
- **False command after a transfer.** The third line is added to itself in the
  command register. A full end address then carries into the operation code
  and gives 01, a half address gives 00 (B333 p. 200, B367 p. 261). The false
  01 can also set φ and skip the next command, so the book leaves that cell
  empty. M142–143 describe the later repair, which the models follow.
- **End address of a recording.** The machine adds 4 so that the last number
  is written completely. Part of the number after it is also recorded
  (B363 p. 262). Description B551 p. 47 records full addresses only, while
  M142 p. 141 also allows halves. The same holds for reading (B360 p. 256).
  Smolnikov wrote later and from operating experience, so halves are accepted.
- **Marked 31.** The gate that adds the loop counter has no input for group
  operations (B326 p. 188, fig. 12.29 at B325), and it opens at И4, before
  the decoder receives 31. The first line would be indexed, as in C, RTL and
  Rattle. M130 p. 129 excludes such commands. The other two lines remain open. The core
  indexes them once.

## Rules confirmed

- The next command is fetched while the current one runs (B312 p. 164).
- 30 changes the command before it is indexed (B443 p. 177, B326 p. 188).
  Both use an 18-bit sum with end-around carry, so they can change the
  operation code.
- 23 skips when the selected key is on. Only keys 1–7 have a gate (B315 p. 168).
- φ in a division takes effect only after its fourth tact (B450 p. 171).
- Only arithmetic operations clear ω (volume II fig. 8.9, A316), so it
  survives control commands.
- Initial start shows counter 0001 and command 0002, reads zone 2 into
  0002–0010 and continues from 0002 (B333 p. 200, B417 p. 203).
