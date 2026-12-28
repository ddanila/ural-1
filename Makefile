# Python 3.11 or later
PYTHON ?= python3

.PHONY: evidence-check catalog books
evidence-check:
	$(PYTHON) reference/check.py
	$(PYTHON) reference/description.py
	$(PYTHON) reference/books.py
	$(PYTHON) tools/catalog.py --check

catalog:
	$(PYTHON) tools/catalog.py

# Needs the local scans and OCR environment. See reference/README.md.
books:
	reference/ocr/vision-env/bin/python reference/books_ocr.py
	$(PYTHON) reference/books.py --build
	$(PYTHON) reference/books.py --local

EMURAL ?= $(if $(wildcard build/emural-pinned/.git),build/emural-pinned,../emural)
export EMURAL
CASE ?= build/quorum/demo.json

.PHONY: quorum-tools quorum-ci quorum-negative quorum-replay quorum-extended quorum-mutants rattle-prove
quorum-tools:
	$(MAKE) -C third_party/dac-emulation build/ural1-run
	$(MAKE) -C "$(EMURAL)" build/ural-run
	$(MAKE) -C rtl
	$(PYTHON) quorum/restore.py

quorum-ci: evidence-check quorum-tools
	$(PYTHON) -m unittest discover -s quorum
	$(PYTHON) quorum/main.py

quorum-extended: evidence-check quorum-tools
	$(PYTHON) quorum/main.py --extended

quorum-negative: quorum-tools
	$(PYTHON) quorum/main.py --negative

quorum-mutants: quorum-tools
	$(PYTHON) quorum/mutants.py

quorum-replay: quorum-tools
	$(PYTHON) quorum/main.py --replay "$(CASE)"

rattle-prove:
	$(MAKE) -C formal/rattle prove

.PHONY: film
film:
	mkdir -p build
	$(PYTHON) tools/ural.py asm examples/film/division-test.asm -o build/film.mem --listing build/film.lst --tape build/film.upt

.PHONY: exhibit
exhibit:
	$(MAKE) -C third_party/dac-emulation wasm-ural1 build/ural1-run
	$(PYTHON) quorum/media.py
	$(PYTHON) quorum/package.py

include isa.mk
include software.mk
include verification.mk
include timing.mk
