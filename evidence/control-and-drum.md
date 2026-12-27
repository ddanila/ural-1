# Control unit and drum against the emulators

Volume III of the technical description explains the drum (chapter 9), the
control unit (chapter 12) and tape transfers (chapter 13). This page compares
it with the rules the models use. It changes no model or expected result.
B is the second file in the [source register](../reference/README.md), with
one-based PDF pages. Printed pages are from volume III. “C” is the pinned
core. EMURAL was not run for this comparison.

## Where the description differs

| Topic | Description | C core | Register |
|---|---|---|---|
| Store close to the next command | The control unit discards the fetched command and fetches it again. This takes one more tact, with the counter held and the decoder empty. B323 p. 182, B324 p. 184, fig. 12.28 (B436) | No extra tact | `write-retry` |
| Command skipped after φ or 23 | It is fetched and occupies a tact without being executed. B315 p. 168, B450 p. 171, fig. 12.16 (B451) | Jumps over it with no tact | `skip-tact` |
| Command modification, 30 | Takes two tacts: one reads the modifier through the instruction channel, the next fetches the command and adds it. B445 p. 175, B443 p. 177 | One tact | `modify-tacts` |
| S and R after a tape transfer | Every number passes through R and S, so the old values are lost. The programmer must clear S first. B357 p. 248, B367 p. 261 | S and R keep their old values | `group-registers` |
| Command register at a stop on φ | The skipped command K+1, with the counter at K+2. B450 p. 171, fig. 12.16. Zhdanyuk Z7 p. 6 gives the command from K+2 | Follows Zhdanyuk | `phi-stop-register` |
| Loop counter after the last pass | Reset to zero and held there, with indexing off. B326 p. 188 | Keeps 7777 or 3777 and the active flag | `loop-end-counter` |

The first three change the number of tacts, not results. The last changes only
the displayed counter, since adding all ones leaves a marked command alone.
The transfer rule matters to a program that uses S or R after a transfer without
loading it.

### How often a fetch is repeated

A write disturbs the read amplifiers for 50–70 µs. The circuit blocks fetches
for about 100 µs. Neighbouring drum positions pass 3.7 µs apart, so about 27
positions are affected. Address counters count up to overflow (B227 p. 12),
so higher addresses pass first and 1776 comes earliest (B570 p. 15).
A store therefore delays a fetch from the same pair of halves or from up to
27 pairs below it. This limit is our estimate from the approximate 100 µs.
Fig. 12.28 agrees with it: storing in 0110 repeats the fetch from 0100, and
storing in 0200 does not disturb the fetch from 0101.
The start of one group of rows can also be disturbed from the previous one.
We infer from fig. 12.27 (B437) that the low address bit has no effect.

[`retries.py`](../verification/retries.py) applies this estimate to C traces.

The last column counts uses of 30, each one tact short. None of these runs
skips a command.

| Program | Tacts in C | Stores | Repeated fetches | Uses of 30 |
|---|---:|---:|---:|---:|
| Euler integration, first 20,000 tacts | 20,000 | 5,537 | 1,537 | 0 |
| ПФК with log32 | 492 | 55 | 27 | 73 |
| Sparse product | 117 | 23 | 10 | 15 |
| Nine standard routines at 1200, and log32 | 602 | 89 | 0 | 11 |

## What the description settles

- **Odd full addresses.** Only the third and fourth read or write pulses pass,
  so only the odd half is used (B244 p. 42 and fig. 9.18, B555). A read puts
  it in the high half of R, because the intake counter starts from the first
  pulse (volume II fig. 8.25, A336). A store writes the low half of S, because
  the output counter is not reset for a full address (B565 p. 25). This is
  what C does. EMURAL stores both halves, as `odd-full-store` in
  [its regression test](../tests/accuracy.py) records.
- **Odd full tape transfers.** The end comparison covers eleven address bits
  including the lowest (fig. 9.18), and full transfers step by two. With both
  ends odd, only odd halves are transferred, as Y224 p. 221 says. With ends of
  different parity the addresses never match, as M141 p. 140 warns. The two
  books describe different cases. C stops on both.
- **False command after a transfer.** The third line is added to itself in the
  command register. A full end address then carries into the operation code
  and gives 01, a half address gives 00 (B333 p. 200, B367 p. 261). The false
  01 can also set φ and skip the next command, so the book leaves that cell
  empty. M142–143 describe the later repair, which the models follow.
- **End address of a recording.** The machine adds 4 so that the last number
  is written completely. Part of the number after it is also recorded
  (B363 p. 262). Description B551 p. 47 records full addresses only, while
  M142 p. 141 also allows halves.
- **Marked 31.** The gate that adds the loop counter has no input for group
  operations (B326 p. 188, fig. 12.29 at B325), and it opens at И4, before
  the decoder receives 31. The first line would be indexed, as in C, RTL and
  Rattle. M130 p. 129 excludes such commands. The other two lines remain open.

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

## Before changing a model

Tact totals in the [workload results](workloads.md) and the visitor display
leave out repeated fetches, skipped commands and the second tact of 30. The C core, the comparison
with EMURAL and the proofs share that convention. Changing it needs a decision
on the default model and a separate session for each model.
