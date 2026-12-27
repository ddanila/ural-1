# Ural-1 control verification

The [scan register](../reference/README.md) defines editions and scan IDs.
The [control evidence](control.json) distinguishes readings from conventions.
The [arithmetic timing audit](timing.md) adds product proofs and pulse traces
to the [arithmetic proofs](../formal/rattle/README.md)
and [quorum](README.md). Historical [software results](workloads.md) measure
complete executions on C and EMURAL only.

## Reproduce

Follow the [project setup](../README.md) with a full EMURAL clone.
The fork's [three fix commits](upstream.md) and both upstream bases must be available
in that clone. Set `EMURAL_FIXES` to its path when using another checkout
for the pinned runner. The default is `../emural`.

On Linux x86-64 use Python 3.14, GCC, Icarus, Yosys (tested with 0.52),
CBMC 6.6.0 and the [pinned Rattle tools](../formal/rattle/README.md).
The extended workflow restores the existing compiler package. No bootstrap,
private scans or OCR are part of verification.

```sh
source ../.iskra-tools/env.sh  # local workstation
make verification-report
make control-replay CASE=build/verification/replay/marked-group.json
```

Open `build/verification/report.md` and `report.json`. The latter contains
proof obligations, solver witnesses, model revisions, field participation,
measured differences and patch results. The solver outputs are separate
from the replayable instruction traces under `build/verification/replay/`.
Rebuild with `make control-prove`, `make equivalence-c`,
`make equivalence-rtl` or `make equivalence-negative` to isolate a step.
Use `make quorum-control` for the frozen executable comparison alone.

## Proof boundaries

The [control specification](../formal/rattle/control/specs/Lib.antt)
defines five outputs at instruction completion. The next PC determines
which unmodified drum half supplies the read port. The other outputs
are complemented F, its activation bit, the effective command and stop
reason. The [bridge](../verification/bridge.py) renders the same definitions
as unsigned C and SystemVerilog. It checks bounds on intermediate expressions,
requires constant positive divisors and implements natural subtraction
with saturation. Trust in that restricted parser, renderer, the Rattle
compiler and the solvers is explicit. No theorem proves the renderer.

| Target | Checked result | Boundary |
|---|---|---|
| [Rattle](../formal/rattle/control/README.md) | 15 contracts and 28 laws | One transition with explicit event and memory inputs. The runner also checks 26 examples. |
| [Production C](../formal/c/README.md) | 20 assertions and 17 covers with CBMC | One whole instruction, including its extra tact, for idle slots, 21–25, 30, 37 and 01. The actual adder supplies φ. Halt data excludes odd full addresses. |
| [RTL](../rtl/README.md) | All five outputs jointly with Yosys SAT, no transition that leaves the counter at 3777, and 11 covers | One combinational transition with a sampled drum port, a legal response and count bits of F other than 3777. The clocked integration is tested in Icarus. |

The counterexamples cover PC saturation, branch inversion, wrong stride,
lost carry, address-only indexing, skipped modification, holding PC on halt,
ignoring overflow stop, keeping an exhausted counter and dropping the last
jump of a loop in RTL. The C mutations change stride and signed
modifier conversion. The report checks both executables on all 40 cover
and fault input vectors against the unmutated specification. Counterexamples
describe deliberate changes to temporary copies.

These results do not prove reachability from reset, whole-program equivalence,
device mechanics, the clocked datapath or historical circuit fidelity.
No new physical circuit evidence is assumed.

## Instruction sequences

The control suite uses seed 1958. It compares all four models on 60
cases. The enabled-key case uses C, Rattle and RTL because the pinned
EMURAL CLI lacks key input. Self-modifying memory uses both complete
machines. Of 62 cases, 56 match, two retain the [known φ difference](disagreements.json)
after overflow and four marked groups remain unresolved. No unresolved
case earns agreement credit.

Each projection carries its own PC, command, F and activation bit. For
each step it computes the address, then reads that half from its own
input image and evaluates the effective command. Branch ω and overflow
events are explicit fixture inputs. Only the complete machines compare
S, R, flags, writes and output. Only Rattle and RTL expose activation.
EMURAL supplies the stored command after fetch. The C runner's original
field describes the retiring instruction at another point in selection,
so it is excluded from that field. Missing participants never receive credit.

The ПФК checksum loop at 3662, the Эра demonstration at 2210 and the
Chapter VII lookup at 2200 use bounded spans from the original job builders.
Data outside the selected spans is zero unless supplied explicitly.
Their control paths illustrate real instruction patterns. No application
result is inferred from a fragment.

M130 p. 129 excludes indexing external-memory groups. In the standalone
probe, 25 0002 selects the marked word 71 0100. EMURAL retains 710100,
while C, RTL and Rattle give 710076. Three seeded modifiers also produce
marked groups. None is executed. The precise hardware response to this
out-of-domain input is unresolved. The models retain their existing rules.
