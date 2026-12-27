"""Prove the RTL boundary and replay SAT covers and counterexamples in Icarus."""
import json
from pathlib import Path
import subprocess
import tempfile

OUT = Path("../build/verification")
INPUTS = "pc cmd f active omega key modifier overflow response stored".split()
OUTPUTS = "next_pc next_f next_active effective stop".split()
REFERENCE = "ref_pc ref_f ref_active ref_effective ref_stop".split()
COVERS = ("wrap repeat_two last_step wrap_two exit_loop modify_negative index_carry "
          "overflow_stop overflow_block skip halt").split()
MUTATIONS = {
    "saturate_pc": ("next_pc = pc + 1'b1;", "next_pc = &pc ? pc : pc + 1'b1;"),
    "index_address_only": ("cyclic(fetched,{7'h7f,next_f[10:0]})",
                           "{fetched[17:12], fetched[11:0] - {1'b0,~next_f[10:0]}}"),
    "hold_pc_on_halt": ("5'o37: stop = 1;", "5'o37: begin stop = 1; next_pc = pc; end"),
    "invert_branch": ("if (omega)", "if (!omega)"),
    "reverse_stride": ("f[11] ?", "!f[11] ?"),
    "keep_exhausted": ("exhausted = &count[10:0]", "exhausted = 1'b0"),
    "drop_last_jump": ("next_pc = target;\n                count",
                       "if (f[10:0] != 11'h7fe) next_pc = target;\n                count"),
    "drop_carry": (" + total[18]", ""),
    "ignore_modifier": ("cyclic(stored,delta)", "stored"),
    "disable_overflow_stop": ("stop = 2;", "stop = 0;"),
}


def solve(source, options):
    script = (f"read_verilog -sv {source} {OUT}/ref.sv miter.sv; "
              "prep -top miter -flatten; sat -set legal 1 -show-ports " + options)
    subprocess.run(["yosys", "-q", "-p", script], check=True)


def witness(source, sim, goal, path):
    solve(source, f"-set {goal} 1 -dump_json {path}")
    if not path.exists():
        raise ValueError(f"No SAT witness for {goal} with {source}")
    signals = json.loads(path.read_text())["signal"]
    values = {s["name"]: int(s.get("data", s["wave"])[0], 2) for s in signals}
    row, dut, ref = ([values[k] for k in keys] for keys in (INPUTS, OUTPUTS, REFERENCE))
    if values["legal"] != 1 or values[goal] != 1 or (dut != ref) != (goal == "mismatch"):
        raise ValueError(values)
    for binary, expected in ((sim, dut), ("../build/control.vvp", ref)):
        observed = subprocess.check_output(["vvp", binary], text=True,
                                          input=" ".join(map(str, row)) + "\n")
        if list(map(int, observed.split())) != expected:
            raise ValueError((binary, row, expected, observed))
    return {"input": row, "rtl": dut, "reference": ref}


def main():
    report = {"inputs": INPUTS, "outputs": OUTPUTS, "proofs": [], "covers": [],
              "mutations": []}
    source = Path("control.sv")
    solve(source, "-verify -prove mismatch 0")
    report["proofs"].append({"name": "control_ref equivalence", "result": "pass",
                             "outputs": OUTPUTS,
                             "assumptions": ["count bits of F are not 3777",
                                             "response <= 2",
                                             "overflow implies opcode 01,03,04,05,06,07"]})
    solve(source, "-verify -prove exhausted 0")
    report["proofs"].append({"name": "counter never left at 3777", "result": "pass",
                             "outputs": ["next_f"],
                             "assumptions": report["proofs"][0]["assumptions"]})
    with tempfile.TemporaryDirectory(dir=OUT) as work:
        root = Path(work)
        for goal in COVERS:
            w = witness(source, "../build/control.vvp", goal, root / (goal + ".json"))
            report["covers"].append({"name": goal, "result": "reached", "witness": w})
        original = source.read_text()
        for name, (old, new) in MUTATIONS.items():
            if original.count(old) != 1:
                raise ValueError(f"Stale mutation {name}")
            changed, sim = root / "changed.sv", root / "changed.vvp"
            changed.write_text(original.replace(old, new))
            subprocess.run(["iverilog", "-g2012", "-s", "control_bench", "-o", sim,
                            changed, "control_bench.sv"], check=True)
            w = witness(changed, sim, "mismatch", root / (name + ".json"))
            report["mutations"].append({"name": name, "result": "detected", "witness": w})
    (OUT / "rtl.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"RTL equivalence passed, {len(COVERS)} covers, {len(MUTATIONS)} mutations detected")


if __name__ == "__main__":
    main()
