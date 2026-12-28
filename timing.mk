.PHONY: timing-test timing-tools rounding-audit timing-replay quorum-timing timing-extended product-prove

timing-test:
	$(PYTHON) verification/test_timing.py
	$(MAKE) -C rtl product-test

timing-tools: quorum-tools
	$(MAKE) -C rtl ../build/product.vvp
ifeq ($(filter verification-report timing-extended,$(MAKECMDGOALS)),)
	$(PYTHON) quorum/restore.py --product
endif

quorum-timing: timing-tools
	$(PYTHON) verification/timing.py

timing-replay: timing-tools
	$(PYTHON) verification/timing.py --replay "$(CASE)"

rounding-audit: workloads
	$(MAKE) -C third_party/dac-emulation build/ural1-exact
	$(PYTHON) verification/rounding.py

# Machine time of the C core against an independent model
.PHONY: clock
clock: workloads
	$(PYTHON) tools/clock.py
	$(PYTHON) tests/film.py third_party/dac-emulation/build/ural1-run

product-prove:
	$(MAKE) -C formal/rattle product-prove
	$(MAKE) -C formal/c product-proof
	$(MAKE) -C rtl product-proof

.NOTPARALLEL: timing-extended
timing-extended: product-prove timing-test timing-tools rounding-audit
	$(PYTHON) verification/timing.py --extended
