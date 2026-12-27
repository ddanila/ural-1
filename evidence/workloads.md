# Historical software on Ural-1

[Run a guided example in DAC](https://ddanila.github.io/dac/ural-1.html#software)
or follow the [build instructions](../README.md). Only the two complete
machines execute software. The [arithmetic projections](devices.md)
also run on RTL and Rattle. Those comparisons cover individual operations.

## Reproduce the matrix

Use the pinned EMURAL checkout and the dac-emulation submodule. Python
3.14 is the regression environment. No scan files or OCR runtime are needed.

```sh
make workloads
make workload ID=pfk-log32
make workload ID=era-demo
make workload ID=E30-standard
make workload-replay CASE=build/workloads/linear/replay.json
```

Open `build/workloads/matrix.md` or read `matrix.json` alongside it.
Each row names the source scans, dataset or input, variant, model and suite
revisions, expected and decoded results and first difference. The job
directory includes a detailed report in `row.json`, generated programs
and `runs.json` with the input hashes, checkpoints, raw registers, printer,
timing and output hashes. EMURAL leaves out the
[extra tacts](control-and-drum.md) that C counts, so their totals differ. A replay embeds the decks and magnetic media,
budgets, switches and original observations. It runs both machines again
without rebuilding the program. A changed input or observation fails.

The comparison orders stages from one, then compares the ordered tape
groups (punched selection, completed playback or recording), halt reason,
PC, φ, ω, S, raw R, counter, command, playback count, printer, and hashes
of the full drum or recorded medium. List indices start at zero. The first
difference refers to these checkpoints. Intermediate arithmetic inside
a stage is outside this comparison. Tacts and instruction totals are
reported separately because the two models count bootstrap and transport
differently. Raw timing is checked against the same runner during replay.

## Results

| Work | Rows | Exact checkpoint matches | Independent check |
|---|---:|---:|---|
| [Smolnikov routines](../library/reconstruction.md) | 20 | 18 | Fixed and floating calls at ⅛ against mathematical functions or packed digits |
| [ПФК](../library/pfk.md) | 19 | 19 | Relocated words, masks and trailers at 0100, 1200 and highest fitting base |
| [ПП-Урал-Эра](../reference/books/era.md) | 3 | 3 | Host vs native magnetic recording, ten increments, polynomial ¼ and root ½ |
| [Chapter VII applications](../examples/era/apps/README.md) | 8 | 7 | Seven algorithms including two weighted-window datasets |
| [Chapter VII exercises](../examples/era/exercises/README.md) | 55 | 55 | All 31 prompts including alternatives and E08's seven replays |

The 102 matches concern these inputs. The three
[documented differences](disagreements.json) are checked on all three
loading paths. The fixed sine entry takes turns. For ⅛ turn (M275–278)
C prints 265011714634 and EMURAL 265011714635. At ⅛ radian (M278–279)
tangent gives 040125675361 and 040125675362. Each difference is one
unit of 2⁻³⁵. Both meet the numerical tolerance. In linear programming
(Y246–253) printer element 1 is 603254105704 versus 603254106104 and
the final drums differ. Each trace passes the gradient and feasibility
checks. The respective gaps from the optimum 2 are 3614189/134217728
and 1807095/67108864. Both fall within the input tolerance. No model
was selected by majority. All three differences disappear when the C core
rounds the exact product once. The [timing audit](timing.md) isolates the first
differing instruction on each loading path.

The [catalogue](../library/catalogue.csv) identifies printed words.
See the [notice](../NOTICE.md) for exclusions from MIT and the
[Chapter VII register](../reference/books/applications.csv) for sources.
The three corrected library zones are identified by the runnable edition.
Chapter VII data are substitutes. The translator is a reconstruction of
algorithms, with no claim to a recovered deck. The tests imported from
[the research snapshot](https://github.com/ddanila/emural/tree/research-2026-12)
are EMURAL regressions unless a source page independently establishes a
result. Run `make regression-extended` for the migrated suites, including
the logarithm sweep, magnetic loader and printed variants. Use
`make workloads-extended` to include the full matrix and arithmetic
quorum. Public pushes run `make workloads-smoke` and replay a known split.
The scheduled and manual workflow also runs the extended checks.

## Publish to DAC

Run `make exhibit-software` and copy `build/software/` to DAC's
`public/ural-1/software/`. Follow the [core refresh instructions](devices.md)
when updating the C pin. The index lists all rows. Selected entries fetch
one bundle containing the listing, inputs, media and expected C checks.
For Эра jobs the browser starts with a blank tape, verifies its recording
against the host output and mounts that recording in a fresh machine.
Run `npx playwright test tests/ural.spec.js` in DAC to check every live job.
