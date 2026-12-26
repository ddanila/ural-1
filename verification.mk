.PHONY: control-prove control-reference control-tools quorum-control control-replay \
 equivalence-c equivalence-rtl equivalence-negative upstream-regression verification-report

control-prove:
	$(MAKE) -C formal/rattle control-prove

control-reference:
	$(PYTHON) verification/bridge.py

equivalence-c: control-reference
	$(MAKE) -C formal/c equivalence-c

equivalence-rtl: control-reference
	$(MAKE) -C rtl control-test equivalence-rtl

# Require counterexamples to deliberate faults and reachable cover goals.
equivalence-negative: equivalence-c equivalence-rtl
	$(PYTHON) verification/test_control.py

control-tools: workload-tools
	$(MAKE) -C rtl ../build/control.vvp
ifeq ($(filter verification-report,$(MAKECMDGOALS)),)
	$(PYTHON) quorum/restore.py --control
endif

quorum-control: control-tools
	$(PYTHON) verification/control.py
	$(PYTHON) verification/test_control.py

control-replay: control-tools
	$(PYTHON) verification/control.py --replay "$(CASE)"

upstream-regression:
	$(PYTHON) verification/upstream.py

# Rebuild the checked executable before running the empirical comparison.
.NOTPARALLEL: verification-report
verification-report: control-prove equivalence-negative quorum-control upstream-regression quorum-extended timing-extended
	$(PYTHON) verification/witnesses.py
	$(PYTHON) verification/report.py
