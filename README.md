# Ural-1

An independent reconstruction of the Soviet Ural-1 vacuum-tube computer for
[Danila’s Archive of Computing](https://github.com/ddanila/dac).

The project starts with the [research and implementation plan](PLAN.md),
the [book and evidence register](reference/README.md) and an
[instruction card](isa/card.md). The [instruction set manual](isa/README.md)
is available as PDF and HTML in English and Russian. Run `make evidence-check` with Python 3.11
or later to check the registers.

[Operate the Ural-1 in DAC](https://ddanila.github.io/dac/ural-1.html).
[Download Ural-1 v1.0.2](https://github.com/ddanila/dac/releases/download/ural-1-v1.0.2/ural-1.html) for
offline use. Open the HTML file in a desktop browser without a server or
internet connection. The guides, program library and tape controls work offline.
[Release notes and checksum](https://github.com/ddanila/dac/releases/tag/ural-1-v1.0.2)

[Download the Linux x86-64 executable](https://github.com/ddanila/dac/releases/download/ural-1-linux-v1.0.0/ural-1-linux-x86_64)
for X11 or XWayland. Run `chmod +x ural-1-linux-x86_64` and then
`./ural-1-linux-x86_64`. It includes offline HTML v1.0.0 and a modified
Tilefinch engine. The emulator core remains MIT licensed. See the
[Linux checksum and separate license terms](https://github.com/ddanila/dac/releases/tag/ural-1-linux-v1.0.0).

[Download Ural-1 for Windows 10/11 x64](https://github.com/ddanila/dac/releases/download/ural-1-windows-v1.0.3/ural-1-windows-x86_64.exe).
The portable executable includes offline HTML v1.0.1. In either version, select
**1957 · Smolnikov** under Console to see the redrawn brass nameplate.
The executable runs without installation. It is unsigned, so
Windows may warn about the publisher. Compare the output of
`Get-FileHash .\ural-1-windows-x86_64.exe` in PowerShell with the
[Windows SHA-256 checksum and see the license terms](https://github.com/ddanila/dac/releases/tag/ural-1-windows-v1.0.3).

[Experimental 32-bit Windows download](https://github.com/ddanila/dac/releases/download/ural-1-windows-x86-legacy-v1.0.0-rc.1/ural-1-windows-x86-legacy.exe)
targets Windows XP SP3 and Pentium III PCs with 512 MB RAM. Genuine XP
and physical Pentium III hardware remain unverified. Keep vintage machines
offline. Verify the unsigned executable against the
[prerelease SHA-256 checksum](https://github.com/ddanila/dac/releases/tag/ural-1-windows-x86-legacy-v1.0.0-rc.1).

See [punched input, magnetic recording and the browser build](evidence/devices.md)
for milestones 4–6.

Milestones 1–3 compare a [C core](third_party/dac-emulation),
an external EMURAL executable and independent [Rattle](formal/rattle/README.md)
and [RTL](rtl/README.md) arithmetic models. See the
[results and replay format](evidence/README.md) and [working rules](AGENTS.md).

Milestone 7 runs [historical software](evidence/workloads.md) on C and
EMURAL. After setup, use `make workloads` for the matrix or
`make workload ID=era-demo` to translate and reload one job.
Open [Historical software](https://ddanila.github.io/dac/ural-1.html#software)
to explore the catalogue in DAC.

Milestone 8 compares [control transitions](evidence/verification.md) across
the four models. Run `make quorum-control` after setup. The full
`make verification-report` adds proofs, witness replays, historical workloads
and regressions for [three independent EMURAL fixes](evidence/upstream.md).

Milestone 9 reconstructs [arithmetic timing and rounding](evidence/timing.md).
Run `make timing-test quorum-timing` for the drum clock, multiplier and
division traces, or `make rounding-audit` for the nine workload paths.

Milestone 10 adds [machine time](evidence/clock.md) to the C core: the drum,
both tapes and the printer. Run `make clock` to compare every tape transfer
with an independent model. It also runs a division test decoded from
[a film of a real machine](evidence/film.md).

## Run on x86-64 Linux

Install Git, Make, Python 3.11+, C and C++17 compilers, curl and Icarus
Verilog. From this checkout use a fresh sibling directory for EMURAL.

```sh
git submodule update --init
git clone https://github.com/ddanila/emural.git ../emural
git -C ../emural checkout --detach dbc8d26ac4fd760a90e571daaa72a971d3e6e750
make quorum-ci quorum-negative quorum-replay
make quorum-replay CASE=build/quorum/replay/self-modify.json
make quorum-extended
make quorum-mutants
make -j4 regression
```

Set `EMURAL` to an existing checkout at that revision if preferred.
The suite verifies the [release binary](quorum/model.json) by SHA-256
before running it. Set `URAL_RATTLE` to a verified local copy for offline
use. No scans or Rattle compiler are needed. Read `build/quorum/report.md`
or inspect per-field counts and first differences in `report.json`
alongside it. The extended run replaces these reports.

For proof builds use the [existing toolchain](formal/rattle/README.md)
and `make rattle-prove`. Run `make -C rtl test synth` with Yosys installed
for separate RTL tests and synthesis checks.

Original work here is [MIT licensed](LICENSE). See the [notice](NOTICE.md)
for sources and exceptions. Andrey Skvortsov’s
[EMURAL](https://github.com/starling13/emural) is a separately licensed
external reference.
