"""One-edge SAT over the clocked product datapath. Replay all witnesses in Icarus."""

import json
import subprocess
import tempfile
from pathlib import Path

OUT = Path("../build/verification/product-rtl.json")
INPUTS = [
    "phase",
    "acc",
    "r",
    "r_low",
    "r_sign",
    "count",
    "multiplier",
    "accumulate",
    "omega",
    "phi",
    "start",
    "op",
    "operand",
]
COVERS = (
    "end_around",
    "discard",
    "positive_tie",
    "negative_tie",
    "accumulate_overflow",
    "late_carry",
    "sign_digit",
)
MUTATIONS = {
    "skip_bit": ("{r[34:0],r_low} >> 1", "{r[34:0],r_low} >> 2"),
    "lose_guard": ("{r[34:0],r_low} >> 1", "{r[34:0],6'd0} >> 1"),
    "drop_carry": (" + {42'b0,sum[43]}", ""),
    "wrong_digit": ("if (multiplier[34])", "if (multiplier[33])"),
    "early_round": ("count==34", "count==33"),
    "wrong_guard": ("s + {36'b0, extra[5]}", "s + {36'b0, extra[4]}"),
    "negative_correction": ("s - {36'b0,!extra[5]}", "s - {36'b0,extra[5]}"),
    "suppress_overflow": ("phi <= accumulate &&", "phi <= 1'b0 &&"),
    "drop_multiplicand_extra": ("r_low <= op==MAC ? r_low : 6'd0;", "r_low <= 0;"),
    "ignore_sign_register": ("{r_sign,40'b0}", "41'b0"),
    "keep_sign_register": ("r_sign <= op==MAC && r_sign;", "r_sign <= r_sign;"),
    "late_flags": ("(seen[1] ^ seen[0])", "(rounded[36] ^ rounded[35])"),
    "keep_product_sign": ("{seen[1],35'b0}", "{r[35],35'b0}"),
}


def solve(source, options):
    script = (
        f"read_verilog -sv -I. -DPRODUCT_FORMAL {source}; prep -top ural; "
        f"sat -seq 2 -set-at 1 admitted 1 {options}"
    )
    return subprocess.check_output(["yosys", "-p", script], text=True)


def replay(source, stimulus, work, fault):
    # Load the symbolic state immediately before the edge. The monitor in
    # product_properties.svh is the same one used in the SAT check.
    test = work / "driver.sv"
    test.write_text(f"""
module driver;
    reg clk=0, reset=0, start={stimulus["start"]};
    reg [4:0] op={stimulus["op"]};
    reg [35:0] operand=36'd{stimulus["operand"]};
    ural dut(.clk(clk),.reset(reset),.start(start),.op(op),.operand(operand));
    initial begin
        {"".join(f"dut.{k}=64'd{stimulus[k]}; " for k in INPUTS[:-3])}
        #1;
        if (dut.admitted !== 1) $fatal(1,"bad stimulus");
        clk=1;
        #1;
        if (dut.mismatch !== {int(fault)}) $fatal(1,"unexpected edge result");
    end
endmodule
""")
    exe = work / "driver.vvp"
    subprocess.run(
        [
            "iverilog",
            "-g2012",
            "-DPRODUCT_FORMAL",
            "-s",
            "driver",
            "-o",
            exe,
            source,
            test,
        ],
        check=True,
    )
    subprocess.run(["vvp", exe], check=True)


def witness(source, goal, work):
    fault = goal == "mismatch"
    options = f"-set-at {2 if fault else 1} {goal} 1 " + " ".join(
        "-show " + key for key in INPUTS
    )
    log = solve(source, options)
    values = {}
    for line in log.splitlines():
        # SAT tables show timestep, signal, decimal, hex and full binary.
        columns = line.split()
        if len(columns) == 5 and columns[0] == "1":
            key = columns[1].removeprefix("\\")
            if key in INPUTS:
                values[key] = int(columns[-1], 2)
    if set(values) != set(INPUTS):
        raise ValueError(f"No complete SAT witness for {goal} in {source}")
    replay("ural.sv", values, work, False)
    if fault:
        replay(source, values, work, True)
    return values


def main():
    OUT.parent.mkdir(exist_ok=True, parents=True)
    OUT.unlink(missing_ok=True)
    solve("ural.sv", "-prove-skip 1 -verify -prove mismatch 0")
    covers, mutations = [], []
    original = Path("ural.sv").read_text()
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for goal in COVERS:
            covers.append(
                {
                    "name": goal,
                    "result": "reached",
                    "witness": witness("ural.sv", goal, work),
                }
            )
        for name, (old, new) in MUTATIONS.items():
            if original.count(old) != 1:
                raise ValueError(f"Stale mutation {name}")
            source = work / f"{name}.sv"
            source.write_text(original.replace(old, new))
            mutations.append(
                {
                    "name": name,
                    "result": "detected",
                    "witness": witness(source, "mismatch", work),
                }
            )
    report = {
        "proofs": [{"name": "product_edge", "result": "pass"}],
        "covers": covers,
        "mutations": mutations,
    }
    OUT.write_text(json.dumps(report, indent=2) + "\n")
    print(
        f"Product edge proved, {len(covers)} covers, {len(mutations)} faults replayed"
    )


if __name__ == "__main__":
    main()
