# Guides for the DAC exhibit

Two short programs for a first visit. The
[exhibit](https://ddanila.github.io/dac/ural-1.html?deck=guide-add) explains each
command, says which button to press and shows what should change.

| Guide | Program | Paper |
|---|---|---|
| [1 + 2](add.asm) | load, add, store, print | 000000000003 |
| [1 + 2 + 3 + 4 + 5](loop.asm) | five passes of a loop with 25 and 24 | 000000000017, octal for 15 |

The programs are original. They use the [instruction card](../../isa/card.md) and its
names, and the readings of addition (M122–124) and loops (M132–134) in the
[instruction evidence](../../reference/isa.md).

- The machine treats a word as a fraction. The guides count in units of its last
  place, so whole numbers appear at the right end of the lamps and the paper.
- Each tape starts with a stop. The visitor can then step through the program or
  press Run.
- Guide 1 ends by reading the sum in the control register. The visitor sets
  address 4204 on its twelve switches (Z12, Z15, see the
  [operator notes](../../reference/manuals.md)).
- The numbers are at 0200. A store closer to the next command would add an
  [idle tact](../../evidence/control-and-drum.md#which-stores-repeat-a-fetch).

`make quorum-ci` runs both tapes on C and EMURAL and compares the paper with the
sums. `make exhibit` writes the tapes for DAC.
