.PHONY: isa isa-html isa-examples isa-stamp
# The PDFs need Markdown 3.10.2, Poppler and Chrome. Set CHROME to its path.
isa: isa-examples
	$(PYTHON) tools/isa_publish.py pdf
isa-html: isa-examples
	$(PYTHON) tools/isa_publish.py html
isa-examples:
	$(MAKE) -C third_party/dac-emulation build/ural1-run
	$(PYTHON) tools/isa_examples.py
isa-stamp:
	$(PYTHON) tools/isa_publish.py stamp
