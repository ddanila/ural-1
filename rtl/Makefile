SIM := ../build/ural.vvp

$(SIM): ural.sv bench.sv
	mkdir -p ../build
	iverilog -g2012 -Wall -s bench -o $@ $^

.PHONY: test synth
test: $(SIM)
	python3 test.py $(SIM)

synth:
	yosys -q -p 'read_verilog -sv ural.sv; synth -top ural; check -assert'
