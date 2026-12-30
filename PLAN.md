# Ural-1 reconstruction plan

## Goal

Reconstruct Ural-1 from historical evidence, check the reconstruction with
separately written models, and bring the C implementation to
[Danila’s Archive of Computing](https://github.com/ddanila/dac).
A visitor should be able to load a tape, step through a calculation and
see why the machine produced each result.

This work builds on the evidence and experiments in the
[EMURAL research fork](https://github.com/ddanila/emural/tree/dbc8d26ac4fd760a90e571daaa72a971d3e6e750).
Milestones 1–10 are implemented. The [measured results](evidence/README.md)
include known disagreements and unresolved readings. See the [device and DAC checks](evidence/devices.md). [Historical workload results](evidence/workloads.md) cover milestone 7.
Working rules for contributors and agents are in [AGENTS.md](AGENTS.md).

## Participants

| Participant | Responsibility | Scope | Location |
|---|---|---|---|
| Manual cases | Expected results worked out from the books | Everything they cover | This repository, `evidence/`, with sources in `reference/` and `isa/` |
| C | Portable, instance-based machine core for native replay and WebAssembly | Whole machine | [dac-emulation](https://github.com/ddanila/dac-emulation), `machines/ural1/` |
| EMURAL | External C++ comparison executable | Whole machine | [ddanila/emural](https://github.com/ddanila/emural) |
| Rattle | Executable specification with explicit proof assumptions | Arithmetic and selected control | This repository, `formal/rattle/` |
| RTL | Datapath, registers and sequencing | Arithmetic and selected control | This repository, `rtl/` |

The [verification report guide](evidence/verification.md) defines the control
projection, proof assumptions and remaining gaps. Only C and EMURAL execute
the full historical workloads.

The evidence register, fixtures, comparator and replay tools live here.
DAC owns the visitor interface and uses the same C core as the native tests.
Follow the [Iskra quorum](https://github.com/ddanila/iskra-1256/tree/main/formal/quorum)
pattern of separate processes and explicit observation boundaries.

The RTL models documented register transfers. Label each timing or circuit
assumption. Claim schematic fidelity only for components supported by
identified drawings and independently checked connections.

## Starting points

| Dependency | Revision |
|---|---|
| EMURAL fork | `dbc8d26ac4fd760a90e571daaa72a971d3e6e750` |
| Rattle | [`3237c1496bb7566637d2bacf51c67d8c984d4e56`](https://github.com/ddanila/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) |
| dac-emulation | `0d2cb79c095a069a21df91a7c632cea40f0485e7` or a later `main` |

- Work runs on the x86-64 Linux build machine, which holds the book scans
  and the Rattle toolchain used for Iskra. Reuse that toolchain as described
  in the [Iskra guide](https://github.com/ddanila/iskra-1256/blob/main/formal/rattle/README.md).
  A new bootstrap takes hours, so ask before starting one.
- Include dac-emulation as a pinned submodule at `third_party/dac-emulation`.
  Push the core there first, then update the pin here.
- Build EMURAL in a separate checkout with `make build/ural-run`. Only its
  executable is used here.
- `make quorum-ci` must not need the scans or the Rattle compiler. As in
  Iskra, publish the Rattle model as a pinned release binary with its hash.

## Evidence

The main sources are the Ural technical description, Zhdanyuk’s operator
manual, Smolnikov’s programming material, the Kitov and Krinitsky textbooks
and Yushchenko’s address-language examples. Page IDs and edition hashes are in
the [source register](reference/README.md). Check the local scans against
those hashes before citing them. Keep scans
and raw OCR out of Git.

For each behavioral claim record the edition, scan, printed page, figure or
table, confidence and unresolved alternatives. The notes in
`reference/` and `isa/` came from the fork. They index the books and also
describe what EMURAL does, so confirm each reading on the scan before a model
relies on it.

### What agreement can show

All models rely largely on the same books, and the pinned EMURAL CPU is
mostly the fork author’s own reading of them. Agreement therefore finds
coding mistakes. It cannot confirm a reading. Worked examples printed in the
books are the primary check, followed by exact integer calculation where the
books define the operation. A majority never settles a disagreement.

### Open readings

Start with the open entries in
[discrepancies.csv](reference/discrepancies.csv). These are:

- S and R after a tape transfer, which depend on tape speed and position
- the time a tape takes to start and stop

Zeros, signs and odd addresses are settled from the
[circuit drawings](evidence/signs-and-odd-addresses.md), and so are the
[extra places](evidence/extra-places.md) of S and R with the sign register.

Fixtures for an open reading carry the status `unresolved` and list the
alternatives. Report what each model does and leave these cases out of the
agreement totals. Only documentary evidence can close one.

## Licensing and independence

- This repository and the C core are MIT licensed. EMURAL is GPL-3.0. Keep
  its source, translated code, headers, UI assets and build dependencies out.
  Run its executable separately on ordinary machine images.
- The [notice](NOTICE.md) records what came from the fork and what the MIT
  license does not cover. Cite the page and quote only what a claim needs.
  Check authorship in Git history before reusing another file from the fork.
- Write each model from the evidence register and the books. While writing
  one, do not open the source of EMURAL or of another model. Use a separate
  agent session per model and record it in the commit message.
- After a split, debug from the replay and the books. Do not copy the other
  model’s behavior to make the split disappear.
- Before importing any other tool, fixture, transcription or program,
  record its author, source, terms and notices. Link to it when rights are
  unclear. Label substitute data and editorial choices.

## Comparison contract

### Machine state

| Field | Width | Notation |
|---|---:|---|
| Drum half, command | 18 bits | 6 octal digits |
| Drum word, R | 36 bits | 12 octal digits |
| S | 37 bits: two sign positions and 35 fraction bits | 13 octal digits |
| Extra positions of S | 6 bits | 2 octal digits, or null |
| PC, loop counter F | 11 and 12 bits | 4 octal digits |
| ω, φ | 1 bit each | 0 or 1, or null |

Use fixed-width strings, preserve both signed zeros and keep the overflow
position. Drum writes, I/O events and the stop reason complete a record.
Null means unavailable and is never equal to an observed zero.

The six extra positions carry over between successive `01`, `03` and `26`
instructions and hold the last digits of a [shift to the
right](evidence/extra-places.md). The EMURAL runner does not print them. Record null there and
expose them with chains of additions whose later results depend on them.

### Runs

- Give every runner the same drum image, device inputs, switch settings and
  tact limit. `ural-run` has no register input, so set S, R and flags with a
  short setup program. Check the starting state before counting a comparison.
- Compare after each completed instruction. Add tact-level comparison only
  where phase definitions agree. An EMURAL `state` row follows the next
  fetch, so its PC and command belong to the next instruction.
- Keep model-specific adapters outside the comparator.

### Reports

`make quorum-ci` writes `build/quorum/report.json` and `report.md`. They
name runner revisions, fixtures and seeds, evidence, participating models,
the first divergent event and observations per field and opcode. A missing
model or field never counts as agreement. Save a standalone replay for every
split and keep splits visible even at 3–1.

An accepted difference needs an entry in `evidence/disagreements.json` with
its reason, source and exact observed values. An unlisted or changed split
fails the run. Report measured agreement separately from formal proofs.

## Research and emulator boundaries

This repository maintains the evidence registers, historical software,
assembler, examples, datasets and Python suites. See the [credits](NOTICE.md)
and [regression commands](evidence/workloads.md). The EMURAL fork maintains
the emulator, Qt UI, headless runner and its own focused tests. The
[research tag](https://github.com/ddanila/emural/tree/research-2026-12)
preserves the comparison revision. Keep the executable pinned even when
the fork advances.

## Milestones

A milestone is complete when its commands pass from a clean checkout and its
results are committed. Build output stays in `build/`.

### 1 · Contract and first comparison

1. Extend the evidence register with a fixture format and manual cases for
   `01`, `02`, `03` and `07`.
2. Write the C arithmetic for these four instructions and an adapter for the
   pinned `ural-run`.
3. Implement validation, comparison, reports and replay.

**Exit check**

- `make quorum-ci` passes for C, EMURAL and the manual cases, including both
  signed zeros, overflow and an addition chain that uses the extra positions.
- `make quorum-negative` alters a result, removes a field and stops a runner.
  Each fault is reported and none raises the coverage.
- `make quorum-replay CASE=path/to/case.json` reproduces a saved split.

### 2 · Arithmetic in four models

Extend C to subtraction of magnitudes, multiplication, accumulation and
normalization. Write the Rattle and RTL models, starting with addition and
then division. Cover worked examples, both zeros, carry and overflow in both
directions, rounding boundaries and seeded operand pairs. Compare the four
division tacts and the held PC where they can be observed.

**Exit check**

- `make quorum-ci` reproduces the documented 13/16 division in all four
  models, and 1/7 against an exact integer calculation.
- The report gives four-way, three-way and pair counts for every arithmetic
  opcode, and lists unresolved cases separately.
- `make quorum-negative` detects one deliberate arithmetic fault per model.
- `make rattle-prove` proves the addition and rounding properties named in
  `formal/rattle/README.md`.

### 3 · CPU, control and drum

Cover all 32 opcode positions in C and EMURAL, including idle codes,
half and full addressing, indexing, command modification, branches, loop
counters and stop behavior. Group `31` may stop as unsupported until devices
exist. Chained programs carry each model’s own state between instructions.
Separate architectural tact counts from assumptions about drum rotation.

**Exit check**

- The report contains an opcode matrix with no blank entry. Each is tested,
  unsupported or unresolved.
- Replays cover address wrap, odd half-word writes, self-modifying
  instructions and overflow stops.

### 4 · Punched tape, printer and console

Model punched input, initial start, printer output, single step, stop and
reset. Keep logical tape timing distinct from measured mechanical timing.

**Exit check** — `make quorum-ci` replays the documented loader with labelled
substitute input from initial start through halt. C and EMURAL agree on
printer events and the final drum.

### 5 · First DAC exhibit

Build the C core for WebAssembly and run it in a DAC Web Worker. Offer one
pinned tape with the vector front panel described below, tape loading, run,
step, pause and reset, a drum view and printer output. Keep verification
executables out of the visitor build.

#### Front panel

Draw the surviving machine’s panel as an original SVG in the style of a
technical illustration, with flat shapes and even line weights. Someone who
has seen the real panel should recognize it. Start with the lamp panel, then
add the desk controls that the pinned tape needs.

- **Layout and look.** Follow photographs of the surviving machine, whose
  nameplate is dated 1959. The fork’s `images/` folder has a set. Restore
  missing lamps and note each restoration.
- **Function.** Follow Zhdanyuk’s manual for what each control does, with
  figure 1 (scan Z23) for locations and figure 6 (Z22) for indications.
  Record differences between the book and the machine.
- **Rights.** Do not embed the photographs, and do not trace them or
  EMURAL’s panel images. The one exception is the 1957 nameplate, whose
  «Урал» script and САМ monogram are redrawn as outlines over the owner’s
  photograph of the plate.
  A photograph may appear beside the drawing as a view of the real machine
  once its author and terms are known and permit it.
- **Faithful parts.** Keep the order of the lamp rows, the groups of three
  lamps per octal digit, the Russian lettering, the clock, the nameplate and
  the red, white and black key columns.
- **Color.** Use a dark grey-green panel with cream lines. Reserve amber for
  lit lamps and active data paths.
- **Explanations.** Show the octal digit under each lamp group. Highlight
  transfers between the drum, R and S as an instruction runs. Fade controls
  that the current tape does not use. Each control offers its name, an
  English translation and the source page. Mark these additions as modern
  aids and let the visitor turn them off.
- **Implementation.** Give every lamp and control a stable ID and drive it
  from the C core’s observations. The panel holds no machine state of its
  own. Support keyboard use, reduced motion and small screens, and never
  convey a state by color alone.

First draw a static lamp panel and show it to the project owner beside the
photograph and the book figure. Wait for approval of the direction before
connecting it to the core or drawing the desk.

**Exit check**

- A browser test matches the native observations for the pinned tape from
  initial start through halt, and exercises step, pause, reset and printer
  capture.
- At selected steps the test reads the lamps back as S, R, PC, command, ω
  and φ and compares them with the core.
- Every visible control either works or is marked inactive, and has a source
  page.

### 6 · Magnetic tape and full operator controls

Add search, playback, recording, write protection and the remaining console
controls. Document the historical spurious addition after full-word transfer
and retain corrected behavior by default. Complete the desk in the vector
panel with these controls.

**Exit check** — `make quorum-ci` covers successful, protected and interrupted
recordings and compares the resulting media and drum.

### 7 · Historical software

Treat each item as a separate deliverable, in this order:

1. The standard library and ПФК relocation
2. The reconstructed ПП-Урал-Эра translator
3. The seven Chapter VII applications
4. The 31 exercises

Record the source and terms of each program. The programs in the fork’s
`library/` and `examples/` are already approved. Start with short
diagnostic decks and compare long runs at named checkpoints. Preserve
independent mathematical checks. Add selected programs to the DAC workbench.

**Exit check** — `make workloads` writes a matrix with expected results,
participating models, first divergence, input provenance and a replay command
for each program. Restricted inputs are optional, and public CI passes
without them.

### 8 · Wider proofs and upstream fixes

Extend Rattle and RTL to selected control behavior. Compare C and RTL with
the specification and publish assumptions, counterexamples and proof
coverage. Extend circuit fidelity when new primary evidence appears.

Propose EMURAL fixes separately, as narrow branches with citations and
regression cases based on the applicable
[upstream](https://github.com/starling13/emural) revision. Check both
`master` and `architecture_change` first. Preserve the fork’s history and
keep research tooling and DAC work out of those branches.

**Exit check** — `make verification-report` separates proofs, empirical
comparisons, unresolved readings and remaining gaps, and can be regenerated
from pinned inputs.

### 9 · Historical accuracy and timing fidelity

Check product rounding against the shift gates and guards in the technical
description. Preserve independently observable arithmetic states at each
tact. Model the drum clock and selected pulses for 05–07. Distinguish the
reported sign of cleared R from its physical latch. Zero cases follow the
[circuits](evidence/signs-and-odd-addresses.md). See [measurements and replay commands](evidence/timing.md).

**Exit check** — `make verification-report` combines the local product
proofs, timing traces and 10,000 seeded comparisons. It isolates the first
differing multiply in sine, tangent and linear programming on each loading
path. The historical workloads retain their mathematical checks.

### 10 · Machine time

Give the C core a clock in nanoseconds that follows the drum, both tapes and
the printer. Leave S and R after a transfer as the circuits would, for a
stated tape speed and starting position. Check it with an independent Python
model written from the [same rules](evidence/clock.md). Rattle, RTL and
EMURAL have no clock and stay as they are. Show the elapsed machine time in
the exhibit and offer real speed.

**Exit check** — `make clock` compares every logged transfer with the
independent model, over the whole ±10% speed range and with deliberate
faults. `make workloads` gives the same results at every tape speed and
starting position tested, or lists the programs that differ.
