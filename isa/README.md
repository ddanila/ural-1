# Ural-1 instruction set architecture

The manual describes the registers, the drum, every operation, the tapes and
the console of the Ural-1, in English and Russian. It is a modern
reconstruction. The preamble says what comes from the books of the 1950s and
1960s and what is new.

| | English | Russian |
|---|---|---|
| Manual | [PDF](https://github.com/ddanila/ural-1/releases/download/isa-v0.1.5/ural-isa.pdf) · [HTML](https://github.com/ddanila/ural-1/releases/download/isa-v0.1.5/ural-isa.html) | [PDF](https://github.com/ddanila/ural-1/releases/download/isa-v0.1.5/ural-isa-ru.pdf) · [HTML](https://github.com/ddanila/ural-1/releases/download/isa-v0.1.5/ural-isa-ru.html) |
| Two-page card | [PDF](https://github.com/ddanila/ural-1/releases/download/isa-v0.1.5/ural-card.pdf) · [HTML](https://github.com/ddanila/ural-1/releases/download/isa-v0.1.5/ural-card.html) | [PDF](https://github.com/ddanila/ural-1/releases/download/isa-v0.1.5/ural-card-ru.pdf) · [HTML](https://github.com/ddanila/ural-1/releases/download/isa-v0.1.5/ural-card-ru.html) |

## Sources of the text

| File | Contents |
|---|---|
| [instructions.json](instructions.json) | Codes, names, flags, times and cited pages, shared with the assembler |
| [en](en) and [ru](ru) | Chapters |
| [isa_entries.py](../tools/isa_entries.py) | Effects, notes, worked examples and the two programs |
| [isa_figures.py](../tools/isa_figures.py) | Drawings of the registers and of direct addressing |
| [isa_text.py](../tools/isa_text.py) | Preamble, notation, glossary and open points |
| [card.md](card.md) and [index.html](index.html) | Short tables made by `make catalog` |

## Build and check

`make isa` runs every worked example on the C core and compares registers,
flags, counters, drum writes, printing and tacts with the printed values.
It then builds the files in `build/isa` and checks that every page fits and
carries its credit. `make isa-examples` runs only the comparison.

The expected values were worked out from the cited rules before the core ran
them. Do not change one to make a run pass. Agreement shows that the manual
and the core read the books the same way, not that the machine did.

Each Russian chapter records the hash of the English chapter it was checked
against, and the build stops when they differ. Review the translation, then
run `make isa-stamp`.
