# Ural reference books

These notes, the [instruction catalogue](../isa/card.md) and their scripts
come from the [EMURAL research fork](https://github.com/ddanila/emural/tree/dbc8d26ac4fd760a90e571daaa72a971d3e6e750).
Maintain them here. They were written beside that emulator, so statements
about “the emulator”, “the CPU” and passing tests describe EMURAL. Test names
in the catalogue and in [discrepancies.csv](discrepancies.csv) refer to that
revision of the fork. Confirm a reading on the scan before a model relies on it.
See the [notice](../NOTICE.md) for quoted passages.

The [EMURAL bibliography](https://github.com/starling13/emural/wiki/en_books)
lists five Russian-language works. The local collection uses the wiki snapshot
`4ea0e04ec1cab3adfe06f60cda15bc14713c00f6`. The scans and offline wiki
are excluded from Git.

| Work | Source | Pages in scan |
| --- | --- | ---: |
| Technical description, volume 2 | [tu2.djvu](https://www.starling13.su/emural/docs/tu2.djvu) | 241 |
| Krinitsky et al., Programming (excerpts) | [krinitsky_progr.djvu](https://www.starling13.su/emural/docs/krinitsky_progr.djvu) | 38 |
| Zhdanyuk, Control panel manual | [zhdanyuk_ural_pult.djvu](https://www.starling13.su/emural/docs/zhdanyuk_ural_pult.djvu) | 24 |
| Smolnikov, Programming the Ural | [Smolnikov_programmirovanie_ural.djvu](https://www.starling13.su/emural/docs/Smolnikov_programmirovanie_ural.djvu) | 331 |
| Kopyssky and Pirogov, Ural, issue 1 (1958) | [Partial transcription](https://github.com/starling13/emural/wiki/kopyssky_pirogov_1) | — |

The fifth entry ends mid-sentence in the wiki and has no linked scan.
The offline copy includes its illustration and the [Zhdanyuk transcription](https://github.com/starling13/emural/wiki/zhdanyuk_pult).

Run `sha256sum -c SHA256SUMS` here to check local scans. The linked server
presented a certificate for `starling13.su` without the `www` hostname.
The downloads used HTTPS with certificate verification disabled. These
hashes record the bytes received and cannot authenticate the publisher.

The [additional textbook register](books/README.md)
covers Kitov and Krinitsky (1959) and Yushchenko (1963). These PDFs
have a [separate checksum file](historical.sha256) for local copies.

## Not located

М. В. Бураков, «Опыт эксплуатации цифровой вычислительной машины "Урал"»,
Советское радио, 1962, 184 pages, describes the running and modification of
one production Ural-1. No scan was found. [CIA index cards](https://archive.org/details/cia-readingroom-document-cia-rdp91-00929r000200950059-2)
list an English translation of pp. 5–19 and 66–75 (chapters I and III) as
FTD-HT-67-313, 29 pages, September 1968.

## Reports on real machines

Local copies are checked by [reports.sha256](reports.sha256) and are not
committed. [Machine time](../evidence/clock.md#reports-from-outside-the-manuals)
compares their figures with the core: RAND RM-2541 (1960, shortened in
[CACM 3(3), pp. 131–166](https://people.eecs.berkeley.edu/~alanmi/publications/other/ware_acm59.pdf)),
Шабанова (1962) and [Charamza](https://archive.org/details/DTIC_ADA363512)
(1961, English translation).

## Checked without a change

| Work | Result |
| --- | --- |
| RAND [RM-3804](https://files.infoua.net/yushchenko/Soviet-Cybernetics-Technology-III_1963.pdf) (1963), pp. 31–44, from Гнеденко, Королюк, Ющенко, «Элементы программирования», 1961 | States S, R and ω for each Ural operation. It clears R after 11, as Y207 does. The register row `shift-register` explains why the circuits take precedence. Yushchenko is an author of both books, so they are not independent |
| RAND [RM-3797](https://apps.dtic.mil/sti/tr/pdf/AD0414793.pdf) (1963), pp. 5–26 | Covers Ural-2 and Ural-4 only. Average search times for the Ural-2 tapes, no start or stop time |

## Complete technical description, volumes I–IV

Two declassified CIA files together hold all four volumes of the 1958
description. Each is a bitonal scan of about 420 dpi. Copies come from the
Internet Archive.

| File | Contents, one-based PDF pages | Pages |
| --- | --- | ---: |
| [CIA-RDP81-01043R004100100001-0](https://archive.org/details/cia-readingroom-document-cia-rdp81-01043r004100100001-0) | Cover sheet and separate operating instructions, volume I in an English translation (to 266), volume II in Russian (268–586) | 586 |
| [CIA-RDP81-01043R004100090001-2](https://archive.org/details/cia-readingroom-document-cia-rdp81-01043r004100090001-2) | Volume IV (1–221), an unrelated cover (222), volume III (223–579). The catalogue title names only volume 4 | 579 |

Volume I covers the general description, instructions, element symbols and
the plug-in packages, with tube-level circuit diagrams and parts lists. Volume
II covers chapters 7–8, volume III the drum, punched tape, magnetic tape and
control unit and their joint work in group transfers (chapters 9–13), and
volume IV power, construction, test equipment, keyboard, verifier, punch and
printer (chapters 14–20).

Cite the first file as A and the second as B with the one-based PDF page, so
A393 is volume II p. 149. The [page register](description/pages.csv) gives the
volume, printed pages and figures of every scan. Volume I uses the stamped
sheet numbers and runs backwards. Volumes II and III photograph one side of
each leaf forwards and the other backwards. Basis `read` means the printed
number was recognized, `sequence` that it follows from neighbouring scans
(an unnumbered fold-out can show the number of a page beside it),
`figure` that the [other scan](scans.csv) ties the plate to that page and
`checked` that it was read by eye. [Gaps](description/gaps.csv) lists printed
pages and figures not located. [Corrections](description/corrections.csv)
says whether a figure was identified from its caption or from a citation in
the text. A location says nothing about legibility.

[Diagrams](description/diagrams.csv) sorts the figures of chapters 8, 9 and 12,
and the main ones of 10 and 11, by unit and block. Kinds include `functional`
(logic), `timing`, `wiring` (tubes and parts of a block) and `cell` (one plug-in
type). Subjects follow the citing text or the title block. They do not show
that a drawing was traced. The captions of 8.6 and 8.9 are interchanged.

The introduction to volume I (A266) warns that the drawings were still being
corrected and may not be exact. Figure 8.47 already contradicts its text.

```sh
python3 reference/description.py                    # check the registers
ocr/vision-env/bin/python description_ocr.py         # from reference/
ocr/vision-env/bin/python description_ocr.py --tiles # reread hard pages
python3 reference/description.py --build
python3 reference/description.py --search 'клапан'
```

`drawings_ocr.py` drafts the lettering of the indexed diagrams for searching.
It needs the OCR environment and a local Ollama model, does not trace wires
and misreads many labels. Its output stays in the ignored `ocr/drawings/`.

Search folds letters this typescript and model confuse, such as ы with н and
ж with х, and can return false matches. Check every reading on the scan.

Keep the PDFs in the ignored `ocr/source/` and check them from this directory
with `sha256sum -c technical-description.sha256`. Reuse rights are unclear,
so do not commit pages or raw text.

## Local Russian OCR with PP-OCRv5

The current outputs live under `ocr/ppocr/`. The pipeline reads the original
DjVu files and uses two neural networks locally through RapidOCR and OpenVINO.
The first detects text regions. The second recognizes East Slavic text.
Neither stage reads any earlier Tesseract output. The partial fifth book is
already text in `wiki/kopyssky_pirogov_1.md`.

### Setup

Use Python 3.12 with DjVuLibre (`ddjvu` and `djvused`), GNU `sha256sum`,
and DejaVu Sans at `/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf`.
From this directory, install the runtime and download the two ONNX models
once. The hashes come from RapidOCR 3.10.1's model manifest.

```sh
uv venv --python 3.12 ocr/vision-env
uv pip install --python ocr/vision-env/bin/python -r requirements-ocr.txt
mkdir -p ocr/models
base=https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv5
curl -fSL --output-dir ocr/models -O "$base/det/ch_PP-OCRv5_det_mobile.onnx"
curl -fSL --output-dir ocr/models -O "$base/rec/eslav_PP-OCRv5_rec_mobile.onnx"
(cd ocr/models && sha256sum -c ../../MODEL_SHA256SUMS)
```

### Offline recognition and export

```sh
ocr/vision-env/bin/python recognize.py
ocr/vision-env/bin/python export_ocr.py
```

Recognition checks source and model hashes, rotates sideways figures, and
reduces the unusually large scans starting at page 166 of volume 2 by a
factor of three. It retries fragmented lines of prose as a single crop when
the boxes are close together. It accepts a retry only if confidence rises
to at least 0.85 and the length changes by at most 10%.

Each book has three outputs under `ocr/ppocr/`.

- The PDF shows grayscale scans with a hidden, searchable text layer.
- UTF-8 text uses form feeds between pages. Scan numbers start at 1 and
  may differ from printed page numbers.
- The CSV lists each page's character count, mean region score, and count
  of regions below 0.8. It flags pages under 100 characters or with a
  mean score below 0.8. Scores are model estimates, not measured accuracy.

The cache under `pages/<book>/` within that directory contains raw detections
in `NNNN.json` and the selected readings in `NNNN.rows` as JSON arrays of
rows. Each region in a row stores `[left, top, right, bottom, text, score]`
in pixels relative to the rendered page. Reruns reuse these files. Move both
files aside to repeat a page or the entire directory to change models.

Check machine words, formulas, and schematic labels against the scans.
The recognizer sometimes confuses Cyrillic, Latin, and numeric characters.
Use the original DjVu for fine schematic details.

## Compare a single page

The shared [manual-ocr toolkit](https://github.com/ddanila/manual-ocr)
records [the Zhdanyuk trial and its limitations](https://github.com/ddanila/manual-ocr/blob/84f4e403cb405871a03f7636e89f5231607643c0/FINDINGS.md).
From its checkout beside this repository, prepare the same crop and reference with

```sh
python3 examples.py ural ../ural-1/reference runs/zhdanyuk-3
```

This checks the DjVu edition and uses the offline wiki. Follow the
[model setup](https://github.com/ddanila/manual-ocr/blob/84f4e403cb405871a03f7636e89f5231607643c0/SETUP.md)
to compare readings on the crop. These trials leave the book PDFs intact.

## Source register

[scans.csv](scans.csv) indexes the physical scans in reading order. T means
volume 2 (`tu2.djvu`), Z means Zhdanyuk (`zhdanyuk_ural_pult.djvu`).
The [edition hashes](SHA256SUMS) bind these keys to the local images. Use
one-based scan numbers in the searchable PDF or DjVu. For example, Z13
is printed page 12.

The folio column follows the printed sequence, including inferred numbers on
illustrations. A dash indicates a plate outside that sequence or a page for
which no number was assigned. F and T in the illustration column mean
figure and table. A question mark marks a provisional identification by
sequence. Sections separated by a slash share a page. The queue is the
original PP-OCR triage flag. A blank flag gives no assurance of accuracy.

Review states apply to content. Unchecked pages have only catalog information.
Partial means selected claims or passages were checked against the scan.
Verified is reserved for an entire checked page. Unresolved means a specific
reading or identification still needs evidence. Keep these distinctions when
adding excerpts. Check the register with `python3 reference/check.py` from the
repository root. Add `--local` to verify the scans and OCR report alignment.

**Pagination exception.** T164 (p. 148) refers to figures 8.46, 8.47
and 8.48. T165 carries 8.46, T166 starts at p. 150, and T169 carries
8.48. This scan lacks p. 149 with figure 8.47, the timing of Нр1. The CIA
copy has it at A393 (see [above](#complete-technical-description-volumes-iiv)).
The register follows the contents on T240 and Z21. Page numbers on inserts
are deliberately left unassigned where they would shift later folios.

## Reviewed evidence

Start with the [operator and arithmetic reference](manuals.md). Its
[Russian passages](transcriptions.md) cover selected readings. The
[audit](https://github.com/ddanila/emural/blob/dbc8d26ac4fd760a90e571daaa72a971d3e6e750/reference/audit.md) maps these to source files and executable checks.
The links use the same scan IDs as the register. T36 remains open over
the sign in the mixed addition example.

The review started with local PP-OCRv5, checked the pages visually and
compared selected crops against independent local Qwen3-VL readings.
See the [shared OCR tools and crop results](https://github.com/ddanila/manual-ocr/blob/b5597ac/FINDINGS.md).
Z13's packed decimal line matched both readings. T34 required visual
correction of both, using the repeated operand in the register row.
Keep Tesseract for historical comparison only. Retain the DjVu, rendered
pages, raw readings, queues and model files locally. Publish checked
text with its scan number and mark incomplete coverage explicitly.

[Smolnikov’s foldouts and all six errata](transcriptions.md#m94104-and-m329331--smolnikov-1961) cover the signal panel, desk, instruction fields and library correction.
