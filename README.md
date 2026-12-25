# Ural-1

An independent reconstruction of the Soviet Ural-1 vacuum-tube computer for
[Danila’s Archive of Computing](https://github.com/ddanila/dac).

The project starts with the [research and implementation plan](PLAN.md),
the [book and evidence register](reference/README.md) and an
[instruction card](isa/card.md). Run `make evidence-check` with Python 3.11
or later to check the registers.

The first experiment will compare four arithmetic instructions in a new C
core and EMURAL with results worked out from the original manuals.
No machine implementation is included yet. Contributors and agents should
also read the [working rules](AGENTS.md).

Original work here is [MIT licensed](LICENSE). See the [notice](NOTICE.md)
for sources and exceptions. Andrey Skvortsov’s
[EMURAL](https://github.com/starling13/emural) is a separately licensed
external reference.
