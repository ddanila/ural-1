"""Check the pinned core, existential cover goals, then two faulty copies."""
import hashlib
import json
from pathlib import Path
import re
import subprocess

BUILD = Path("../../build/verification")
CORE = Path("../../third_party/dac-emulation/machines/ural1/ural1.c")
FIELDS = {
    "inputs": "pc cmd f active omega keys hi lo s r extra phi lamp overflow response stored",
    "actual": "next_pc next_f next_active effective stop",
    "expected": "next_pc next_f next_active effective stop",
}


def run(label, source, *extra, harness="step.c", includes=None):
    cmd = ["cbmc", "-I", str(includes or CORE.parent), "-I", str(BUILD),
           *([harness] if harness else []), str(source),
           "--unwind", "3", "--unwinding-assertions", "--arrays-uf-always",
           "--trace", "--json-ui", "--slice-formula", *extra]
    path = BUILD / f"cbmc-{label}.json"
    with path.open("w") as log:
        proc = subprocess.run(cmd, stdout=log)
    data = json.loads(path.read_text())
    status = "success" if proc.returncode == 0 else "failure"
    if proc.returncode not in (0, 10) or data[-1].get("cProverStatus") != status:
        raise RuntimeError(f"CBMC error, see {path}")
    results, = [item["result"] for item in data if "result" in item]
    for item in results:
        if item["status"] not in ("SUCCESS", "FAILURE"):
            raise RuntimeError(f"Incomplete check in {path}")
    return results


def witness(prop, names=FIELDS):
    fields = {}
    for step in prop["trace"]:
        if step["stepType"] == "output":
            key = step["outputID"]
            values = [int(value["binary"], 2) for value in step["values"]]
            fields[key] = dict(zip(names[key].split(), values, strict=True))
    if fields.keys() != names.keys():
        raise ValueError("Missing CBMC witness fields")
    return fields


def main():
    report = BUILD / "c.json"
    report.unlink(missing_ok=True)
    version = subprocess.check_output(["cbmc", "--version"], text=True).strip()
    if version.split()[0] != "6.6.0":
        raise RuntimeError(f"Expected CBMC 6.6.0, found {version}")
    step = Path("step.c").read_text()
    checks = re.findall(r"^ +CHECK\((.+)\);", step, re.M)
    goals = re.findall(r"^ +COVER\((\w+),", step, re.M)
    proofs, covers, mutations = [], [], []
    results = run("proof", CORE)
    for item in results:
        if item["status"] != "SUCCESS":
            raise RuntimeError(f"{item['property']} failed, see cbmc-proof.json")
        if item["property"].startswith("main.assertion."):
            proofs.append(dict(name=item["description"], result="pass"))
    if sorted(p["name"] for p in proofs) != sorted(checks) or not proofs:
        raise ValueError("Missing production assertion")

    # Negated reachability assertions must each yield their own counterexample.
    for item in run("reach", CORE, "-DREACH"):
        if item["status"] == "FAILURE":
            if not item["description"].startswith("reach "):
                raise ValueError(f"Unexpected failure {item['property']}")
            covers.append(dict(name=item["description"][6:], result="reached",
                               witness=witness(item)))
    if sorted(c["name"] for c in covers) != sorted(goals) or not covers:
        raise ValueError("Unreachable goal, see cbmc-reach.json")

    source = CORE.read_text()
    for name, old, new, target in [
        ("stride", "m->f & 04000 ? 1 : 2", "1", "m.f == ref.next_f"),
        ("modifier", "modifier ^= 0377777", "modifier ^= 0377776",
         "m.command == ref.effective"),
    ]:
        if source.count(old) != 1:
            raise ValueError(f"Expected one site for {name}")
        mutant = BUILD / f"mutant-{name}.c"
        mutant.write_text(source.replace(old, new))
        failures = [p for p in run(name, mutant) if p["status"] == "FAILURE"]
        hit, = [p for p in failures if p["description"] == target]
        if any(p["description"] not in checks for p in failures):
            raise ValueError(f"Unexpected safety failure for {name}")
        mutations.append(dict(name=name, result="detected", property=target,
                              before=old, after=new, witness=witness(hit)))

    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in [CORE, CORE.with_suffix(".h"), BUILD / "ref.h", Path("step.c")]}
    data = dict(tool=f"CBMC {version}", sha256=hashes, unwind=3, proofs=proofs,
                covers=covers, mutations=mutations)
    report.write_text(json.dumps(data, indent=2) + "\n")
    print(f"CBMC passed {len(proofs)} assertions, reached {len(covers)} goals,"
          f" detected {len(mutations)} mutations")


if __name__ == "__main__":
    main()
