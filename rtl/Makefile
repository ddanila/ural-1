SIM := ../build/ural.vvp

$(SIM): ural.sv bench.sv
	mkdir -p ../build
	iverilog -g2012 -Wall -s bench -o $@ $^

.PHONY: test synth
test: $(SIM)
	python3 test.py $(SIM)

synth:
	yosys -q -p 'read_verilog -sv ural.sv; synth -top ural; check -assert'

CONTROL := ../build/control.vvp
CPU := ../build/control_cpu.vvp

$(CONTROL): control.sv control_bench.sv
	mkdir -p ../build
	iverilog -g2012 -Wall -s control_bench -o $@ $^

$(CPU): ural.sv control.sv control_cpu.sv cpu_bench.sv
	mkdir -p ../build
	iverilog -g2012 -Wall -s cpu_bench -o $@ $^

.PHONY: control-test equivalence-rtl
control-test: $(CONTROL) $(CPU)
	vvp $(CPU)
	yosys -q -p 'read_verilog -sv ural.sv control.sv control_cpu.sv; synth -top control_cpu; check -assert'

equivalence-rtl: $(CONTROL) ../build/verification/ref.sv
	python3 prove.py
