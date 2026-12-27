# Notice

Original code and documentation here are © LLM, Danila Sukharev, 2026, under
the [MIT license](LICENSE). They are a modern reconstruction of a 1950s machine.

`reference/`, `isa/` and `tools/catalog.py` were written by Danila Sukharev
in the [EMURAL research fork](https://github.com/ddanila/emural/tree/dbc8d26ac4fd760a90e571daaa72a971d3e6e750)
and are published here under MIT by their author. No upstream EMURAL file
is included.

Short passages, tables and worked examples quoted from the books listed in
[reference/README.md](reference/README.md) and
[reference/books/README.md](reference/books/README.md) remain subject to
the rights of their authors and publishers. The MIT license does not cover them.

The [pinned arithmetic release](https://github.com/ddanila/ural-1/releases/tag/arithmetic-e72d3449),
[control release](https://github.com/ddanila/ural-1/releases/tag/control-5f104d75)
and [product release](https://github.com/ddanila/ural-1/releases/tag/product-446664e3)
include code from the [Rattle toolchain](https://github.com/ddanila/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56).
See the license and notice files distributed with each executable.

The magnetic fixtures use Danila Sukharev’s reconstructions in
[EMURAL library/media](https://github.com/ddanila/emural/tree/dbc8d26ac4fd760a90e571daaa72a971d3e6e750/library/media),
approved for this project. The decks and tapes containing Smolnikov’s
listings are excluded from MIT. See the [loader notes](https://github.com/ddanila/emural/blob/dbc8d26ac4fd760a90e571daaa72a971d3e6e750/library/magnetic.md)
for M261–263, substitute zones 4–6, the repaired jump and the three
routine corrections. The source manifests credit each routine by scan.
The Zhdanyuk boot words (Z18–20 pp. 17–19) have the same exclusion.
No recovered original media are claimed.

## Historical software

Danila Sukharev authored the research tools, tests, annotations, examples
and reconstructions imported from [his fork at dbc8d26](https://github.com/ddanila/emural/tree/dbc8d26ac4fd760a90e571daaa72a971d3e6e750).
The migration includes no upstream emulator source. The owner's approval
covers publishing the listings, reconstructions and original programs.
The MIT grant excludes printed listings and tapes containing those words.
This applies to both literal and corrected editions.

* [Smolnikov catalogue](library/catalogue.csv) identifies every routine and
  ПФК by scan (printed page = scan minus one). The .oct files transcribe
  the book. [Corrections](library/reconstruction.md) and [loader variants](library/magnetic.md)
  distinguish edited, annotated and substitute material.
* [Published algorithms](examples/historical/README.md) and the
  [nine diagnostics](examples/README.md) identify sources and editorial
  placements. The [Эра translator](reference/books/era.md),
  [applications](examples/era/apps/README.md) and
  [exercises](examples/era/exercises/README.md) are reconstructions with
  new datasets. [Chapter inventory](reference/books/applications.csv)
  gives the scan ranges. The compiler, adapters and test harnesses are
  modern research tools.
