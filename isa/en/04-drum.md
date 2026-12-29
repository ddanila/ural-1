# Drum and addresses

The drum holds 2048 half words, at addresses 0000–3777. A command is one half word. A full number takes two neighbouring half words, and its address is even (T5).

## The operand address

The low twelve bits of a command are the operand address. Bit 12 selects the length.

FIGURE address

The command names the cell itself. This is direct addressing. Bit 18 marks an indexed command, whose address changes before it is used (chapter 8).

The assembler accepts @0400 for 4400. A full address with an odd number uses the odd half word alone (B244). STORE and NORM then write the low half of S. The books on programming exclude such addresses.

Any half word can be data, a command or half of a longer number. Programs often change their own commands. Address 0000 is an ordinary cell in this description. The books do not agree on that point (M106).

## Position on the drum

A full word occupies four rows of nine bits, one in each of four zones. A half word occupies two rows (T5). All words pass the heads once in every turn, so an address does not change how long a read takes. Bits 2–10 of the address give the position within a zone. The position matters in one case only.

## A store close to the next command

A write disturbs the read amplifiers for a short time. If the next command passes the heads just then, the machine fetches it again, and one idle tact is added (B323 and M128). Let d be the position of the stored word minus the position of the next command. The second fetch happens for d from 0 to 27, and for d of −491 or less. Results do not change. The limit 27 is inferred from a time of about 100 µs (B399).

Sources · T5 T6 T14 M106 M114 M115 M128 B244 B323 B399 B436
