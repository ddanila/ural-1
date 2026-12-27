# Reading the architecture

Ural-1 is a single-address binary computer of the 1950s. Its program and data share a magnetic drum, and one command normally takes one turn of that drum. This manual describes what a program can observe: the registers, the drum, the tapes, the printer and the two condition signals.

## Which behavior to implement

Implement the rules in chapters 2–10 and check them against the examples in the instruction reference. Appendix C lists the points where the books disagree or say nothing. A program that avoids those points behaves the same under every known reading.

## Conventions

Addresses, commands and machine words are octal. Counts, times and bit widths are decimal. Bits are numbered from one, starting at the least significant bit, as in the original books. Bit 36 is the sign of a full word.

The Soviet names, such as Сл1 and Пб, come from the books. The Latin names, such as ADD and STORE, belong to the modern assembler of this project. No Soviet source uses them.

## Evidence

Letters with numbers cite scanned pages. T is volume II of the technical description, B is volume III, K is Krinitsky, M is Smolnikov and Z is Zhdanyuk. The number counts pages of the scan from one. Appendix A gives the printed page for each.

**Documented** means that a book states the rule. **Inferred** means that a rule follows from a drawing or a time given in a book. **Open** means that the evidence does not settle the point. Agreement between modern models never turns an open point into a documented one.

Sources · T5 T7 M115 K24 K34
