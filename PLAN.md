# Ural-1 reconstruction plan

## Goal

Reconstruct Ural-1 from historical evidence, compare four independently
executed models, and bring the verified C implementation to
[Danila’s Archive of Computing](https://github.com/ddanila/dac).
A visitor should be able to load a tape, step through a calculation and
see why the machine produced each result.

This roadmap continues the seven milestones of the
[EMURAL research fork](https://github.com/ddanila/emural/tree/dbc8d26ac4fd760a90e571daaa72a971d3e6e750).
Milestones 8–14 are planned. The first deliverable is a reproducible
arithmetic comparison.

## Responsibilities

| Participant | Responsibility | Location |
|---|---|---|
| Rattle | Executable arithmetic and control specification with explicit proof assumptions | This repository, under `formal/rattle/` |
| C | Portable, instance-based machine core for native replay and WebAssembly | [dac-emulation](https://github.com/ddanila/dac-emulation), under `machines/ural1/` |
| RTL | Independently reconstructed datapath, registers and control sequencing | This repository, under `rtl/` |
| EMURAL | External C++ comparison executable | [ddanila/emural](https://github.com/ddanila/emural), initially pinned to `dbc8d26ac4fd760a90e571daaa72a971d3e6e750` |

Keep the evidence register, fixtures, comparator and replay tools here.
Pin the C core and Rattle toolchain by revision. DAC will own the visitor
interface and consume the same C core used by native tests. Follow the
[Iskra quorum](https://github.com/ddanila/iskra-1256/tree/main/formal/quorum)
pattern of separate processes and explicit observation boundaries.

The RTL will initially model documented register transfers. Label each
timing or circuit assumption. Claim schematic fidelity only for components
supported by identified drawings and independently checked connections.

## Evidence and licensing

- Use the Ural technical description, Zhdanyuk’s operator manual, Smolnikov’s
  programming material and Yushchenko’s address-language examples. Record
  edition, scan, printed page, figure or table, confidence and unresolved
  alternatives for each behavioral claim. Keep scans and raw OCR local.
- Write the new models independently from documented behavior. Keep the
  MIT implementation free of EMURAL source, translated code, headers, UI
  assets and build dependencies. Run its GPL-licensed executable separately
  against ordinary machine images and compare exported observations.
- Before importing any existing tool, fixture, transcription or program,
  establish authorship, source, applicable terms and redistribution rights.
  Record approved provenance and notices. Link to external material when
  reuse rights remain uncertain. Label substitute data and editorial choices.
- Preserve the existing fork and its history. Prepare narrow fixes with
  citations and regression cases on branches based on the applicable
  [upstream](https://github.com/starling13/emural) revision. Check both
  `master` and `architecture_change` before proposing a change. Keep research
  infrastructure and DAC development separate from those patches.

## Comparison contract

Give every runner the same initial state, drum image, device inputs and
execution limit. Use a short setup program where direct state injection is
unavailable. Check the observed starting state before counting a comparison.
Keep model-specific adapters outside the comparator.

Represent machine words as fixed-width octal strings, six digits per half
and twelve per full word. Preserve both signed zeros. Record the PC,
instruction, S and R, ω and φ, drum writes, I/O events and stop reason.
Compare at instruction boundaries first. Add tact-level comparisons only
where phase definitions and observations agree. Distinguish an unavailable
signal from an observed zero.

Each report must identify runner revisions, fixture and seed, evidence,
observed fields, participating models and the first divergent event.
Save a standalone replay for every split. Count observations per field and
opcode. A missing model cannot count as agreement. Keep disagreements
visible even at 3–1. Resolve them against documentary evidence and worked
examples. Track measured agreement separately from formal proofs.

## Milestones

### 8 · Evidence register and quorum harness

1. Inventory reusable material and record provenance decisions. Establish
   the machine-state contract and manual-derived expected results.
2. Build the pinned headless EMURAL executable externally. Exercise its
   existing image, trace, printer and final drum interfaces. Document gaps.
3. Implement fixture validation, normalization, reporting and replay.
   Target `make quorum-ci` for bounded checks and
   `make quorum-replay CASE=path/to/case.json` for one saved failure.

**Exit check** — Replay a documented arithmetic fixture, preserve signed
zero, detect a deliberately altered result and report missing observations
without inflating coverage.

### 9 · Four-way arithmetic pilot

Implement signed addition and subtraction, multiplication and accumulation,
normalization and four-tact division in Rattle, C and RTL. Derive each
implementation separately. Start with worked examples, then exercise both
zeros, carry and overflow in both directions, rounding boundaries, zero
divisors and seeded operand pairs. Check intermediate division states and
the held PC where observable.

**Exit check** — Reproduce the documented 13/16 division and the rounding
boundary case for 1/7. Report actual four-way coverage, preserve every
split and demonstrate that a faulty implementation is detected.

### 10 · CPU, control and drum

Cover all 32 opcode positions, including idle codes, half/full addressing,
indexing, command modification, branches, loop counters and stop behavior.
Add chained programs that carry each model’s own state between instructions.
Separate architectural tact counts from assumptions about physical rotation.

**Exit check** — Produce an opcode coverage matrix and replay traces for
address wrap, odd half-word writes, self-modifying instructions and overflow
stops. Explain every excluded field or unresolved mismatch.

### 11 · Devices and operator controls

Model punched input, magnetic search, playback, recording, write protection,
printer output, initial start and console stepping. Keep logical media timing
distinct from measured mechanical timing. Document the historical spurious
addition after full-word transfer and retain corrected behavior by default.

**Exit check** — Replay the documented loader with labelled substitute
inputs, compare printer events and drum writes, and verify protected and
interrupted recordings.

### 12 · Historical software qualification

Qualify the standard library, ПФК relocation, reconstructed ПП-Урал-Эра,
the seven Chapter VII applications and all 31 exercises. Start with short
diagnostic decks. Compare long runs at named checkpoints and report which
models completed each workload. Preserve independent mathematical checks.

**Exit check** — Build a workload matrix with expected results, first
divergences, input provenance and replay instructions. Keep restricted
inputs optional and supply redistributable fixtures for public CI.

### 13 · DAC exhibit

Build the C core for WebAssembly and run it in a DAC Web Worker. Create
original console artwork, a drum and register inspector, tape controls,
printer output and a programming workbench. Offer selected recorded traces
with source citations. Keep verification executables out of the visitor build.

**Exit check** — Match native and browser observations for a pinned tape
from initial start through halt. Test stepping, pause, reset, media changes
and printer capture in browser automation.

### 14 · Equivalence and upstream fixes

Prove bounded arithmetic and control properties, compare C and RTL against
the specification, and publish assumptions, counterexamples and proof
coverage. Extend circuit fidelity as new primary evidence becomes available.
Maintain a separate queue of reproducible EMURAL fixes for upstream review.

**Exit check** — Publish a reproducible verification report separating
proofs, empirical comparisons, documentary conflicts and remaining gaps.
