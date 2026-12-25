# Python 3.11 or later
PYTHON ?= python3

.PHONY: evidence-check catalog books
evidence-check:
	$(PYTHON) reference/check.py
	$(PYTHON) reference/books.py
	$(PYTHON) tools/catalog.py --check

catalog:
	$(PYTHON) tools/catalog.py

# Needs the local scans and OCR environment. See reference/README.md.
books:
	reference/ocr/vision-env/bin/python reference/books_ocr.py
	$(PYTHON) reference/books.py --build
	$(PYTHON) reference/books.py --local
