.PHONY: log32 test-library-extended
log32: build/ural-run
	$(PYTHON) tools/smolnikov.py 200000000000 100000000000 -o build/log32.mem
	$(PYTHON) tools/smolnikov.py 200000000000 100000000000 -o build/log32.upt
	build/ural-run build/log32.mem --trace build/log32.trace
	build/ural-run build/log32.upt

test-library-extended: build/ural-run
	$(PYTHON) tests/library.py build/ural-run --extended
.PHONY: pfk test-pfk historical test-historical
pfk: build/ural-run
	$(PYTHON) tools/pfk.py log32 -o build/pfk-log32
	build/ural-run build/pfk-log32.mem
	build/ural-run build/pfk-log32.upt --magnetic build/pfk-log32.umt --trace build/pfk-log32.trace
	$(PYTHON) tools/pfk_trace.py build/pfk-log32.trace

test-pfk: build/ural-run
	$(PYTHON) tests/pfk_jobs.py build/ural-run

historical: build/ural-run
	$(PYTHON) tools/historical.py build/historical
	build/ural-run build/historical/euler.upt

test-historical: build/ural-run
	$(PYTHON) tests/historical_jobs.py build/ural-run
	$(PYTHON) tests/address_language.py build/ural-run

.PHONY: test-standard
test-standard: test-pfk
	$(PYTHON) tests/standard_jobs.py build/ural-run

.PHONY: test-magnetic library-tape historical-loader test-historical-loader
test-magnetic: build/ural-run
	$(PYTHON) tests/magnetic.py build/ural-run

library-tape: build/ural-run
	$(PYTHON) tools/library_tape.py build/media
	@set -e; for variant in printed runnable; do \
		build/ural-run build/media/record-$$variant.upt --magnetic-write --dump-magnetic build/media/$$variant-cpu.umt; \
		cmp build/media/$$variant.umt build/media/$$variant-cpu.umt; \
	done

historical-loader: library-tape
	build/ural-run build/media/loader.upt --magnetic build/media/runnable-cpu.umt --resume-at 0005 --resume-at 3720 --dump-drum build/media/loaded.mem --trace build/media/loader.trace
	build/ural-run build/media/demo.upt --magnetic build/media/runnable-cpu.umt --resume-at 0005

test-historical-loader: build/ural-run
	$(PYTHON) tests/library_loader.py build/ural-run

.PHONY: era era-native era-float era-demo test-era test-era-extended
era:
	$(PYTHON) tools/era.py build examples/era/demo.era -o build/era
era-native: build/ural-run
	$(PYTHON) tools/era.py build examples/era/demo.era -o build/era --verify build/ural-run
era-float: build/ural-run
	$(PYTHON) tools/era.py build examples/era/polynomial.era --data examples/era/polynomial.asm -o build/era-float --verify build/ural-run
	build/ural-run build/era-float/reload.upt --magnetic build/era-float/native.umt
era-demo: era-native era-float
	$(PYTHON) tools/era.py build examples/era/sqrt.era --data examples/era/sqrt.asm --routine sqrt@1200 -o build/era-sqrt --verify build/ural-run
	build/ural-run build/era-sqrt/reload.upt --magnetic build/era-sqrt/native.umt
	build/ural-run build/era/reload.upt --magnetic build/era/native.umt
test-era: build/ural-run
	$(PYTHON) tests/era_jobs.py build/ural-run
test-era-extended: build/ural-run
	$(PYTHON) tests/era_jobs.py build/ural-run --extended

.PHONY: era-apps era-lookup era-sigma era-production test-era-apps test-era-apps-extended
era-apps: era-square era-schedule era-linear era-weights era-lookup era-sigma era-production
era-lookup era-sigma era-production: era-%: build/ural-run
	$(PYTHON) tools/era_apps.py $* -o build/era-apps/$*
test-era-apps: build/ural-run
	$(PYTHON) tests/chapter7.py build/ural-run
	$(PYTHON) tests/era_applications.py build/ural-run
test-era-apps-extended: build/ural-run
	$(PYTHON) tests/era_applications.py build/ural-run --extended
	$(PYTHON) tests/chapter7.py build/ural-run --extended

.PHONY: era-linear era-weights test-era-overlays test-era-chapter7
era-weights: build/ural-run
	$(PYTHON) tools/era_apps.py weights -o build/era-apps/weights
	$(PYTHON) tools/era_apps.py weights --data examples/era/apps/weights/symmetric.json -o build/era-apps/symmetric
test-era-overlays: build/ural-run
	$(PYTHON) tests/chapter7.py build/ural-run --overlays
test-era-chapter7: test-era-apps test-era-exercises
era-linear: build/ural-run
	$(PYTHON) tools/era_apps.py linear -o build/era-apps/linear
.PHONY: era-schedule
era-schedule: build/ural-run
	$(PYTHON) tools/era_apps.py schedule -o build/era-apps/schedule
.PHONY: era-square
era-square: build/ural-run
	$(PYTHON) tools/era_apps.py square -o build/era-apps/square

.PHONY: era-exercise era-exercises test-era-exercises test-era-exercises-extended
E ?= 01
era-exercise: build/ural-run
	$(PYTHON) tools/era_exercises.py E$(E) -o build/exercises/E$(E)/default
era-exercises: build/ural-run era-apps
	$(PYTHON) tools/era_exercises.py all -o build/exercises
	$(PYTHON) tools/era_workbook.py
test-era-exercises: build/ural-run
	$(PYTHON) tests/exercises.py build/ural-run
test-era-exercises-extended: build/ural-run
	$(PYTHON) tests/exercises.py build/ural-run --extended

.PHONY: build/ural-run regression regression-extended
build/ural-run:
	$(MAKE) -C "$(EMURAL)" build/ural-run
	mkdir -p build
	ln -sfn "$(abspath $(EMURAL))/build/ural-run" $@

# Independent suites, each in its own temporary folder. Use make -j.
SUITES := $(addprefix suite-,accuracy programs library pfk_jobs standard_jobs historical_jobs address_language magnetic library_loader era_jobs era_applications chapter7 exercises)
.PHONY: $(SUITES)
regression: $(SUITES)
$(SUITES): suite-%: build/ural-run
	$(PYTHON) tests/$*.py build/ural-run

regression-extended: regression test-library-extended test-era-extended test-era-apps-extended test-era-overlays test-era-exercises-extended

.PHONY: workload-tools workload workload-replay workloads workloads-smoke workloads-extended exhibit-software
workload-tools:
	$(MAKE) -C third_party/dac-emulation build/ural1-run
	$(MAKE) -C "$(EMURAL)" build/ural-run

workloads: workload-tools
	$(PYTHON) tools/workloads.py
workload: workload-tools
	$(PYTHON) tools/workloads.py --case "$(ID)"
workload-replay: workload-tools
	$(PYTHON) tools/workloads.py --replay "$(CASE)"
workloads-smoke: workload-tools
	$(PYTHON) tools/workloads.py --smoke
workloads-extended: regression-extended workloads quorum-extended
exhibit-software: workloads
	$(PYTHON) tools/exhibit_software.py
