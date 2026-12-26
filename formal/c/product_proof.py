"""Check one product step and the final rounding for arbitrary register contents."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from prove import BUILD, run, witness

FIELDS = {
    "inputs": "sum register negative take",
    "actual": "shifted next rounded",
    "expected": "shifted next rounded",
}
FAULTS = [
    ("truncate", "part >>= 1;", "part = (part >> 1) & ~UINT64_C(1);",
     "shifted * 2 + r % 2 == r"),
    ("transfer", "return take ?", "return !take ?", "next == expected"),
    ("carry", " + (sum >> 43)", "", "next == expected"),
    ("round", "magnitude + 040", "magnitude + 037", "rounded == finish"),
]


def main(core):
    BUILD.mkdir(parents=True, exist_ok=True)
    report = BUILD / "product-c.json"
    report.unlink(missing_ok=True)
    version = subprocess.check_output(["cbmc", "--version"], text=True).strip()
    if version.split()[0] != "6.6.0":
        raise RuntimeError(f"Expected CBMC 6.6.0, found {version}")
    step = Path("product.c").read_text()
    source = core.read_text()
    harness = BUILD / "product-target.c"

    def solve(label, code, *extra):
        harness.write_text(code + "\n" + step)
        return run("product-" + label, harness, *extra, harness=None, includes=core.parent)

    proofs, covers, mutations = [], [], []
    checks = re.findall(r"^ +CHECK\((.+)\);", step, re.M)
    goals = re.findall(r"^ +COVER\((\w+),", step, re.M)
    for result in solve("step", source):
        if result["status"] != "SUCCESS":
            raise ValueError(f"CBMC failed {result['property']}")
        if result["property"].startswith("main.assertion."):
            proofs.append(dict(name=result["description"], result="pass"))
    if sorted(p["name"] for p in proofs) != sorted(checks) or not checks:
        raise ValueError("Missing product check")
    for result in solve("reach", source, "-DREACH"):
        if result["status"] == "FAILURE":
            if not result["description"].startswith("reach "):
                raise ValueError(f"Unexpected failure {result['property']}")
            covers.append(dict(name=result["description"][6:], result="reached",
                               witness=witness(result, FIELDS)))
    if sorted(c["name"] for c in covers) != sorted(goals) or not goals:
        raise ValueError("Unreachable product goal")
    for name, old, new, target in FAULTS:
        if source.count(old) != 1:
            raise ValueError(f"Expected one site for {name}")
        failures = [r for r in solve(name, source.replace(old, new))
                    if r["status"] == "FAILURE"]
        hit, = [r for r in failures if r["description"] == target]
        if any(r["description"] not in checks for r in failures):
            raise ValueError(f"Unexpected safety failure for {name}")
        mutations.append(dict(name=name, result="detected", property=target,
                              before=old, after=new, witness=witness(hit, FIELDS)))
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in [core, core.with_suffix(".h"), Path("product.c")]}
    data = dict(tool=f"CBMC {version}", sha256=hashes, unwind=3, proofs=proofs,
                covers=covers, mutations=mutations)
    report.write_text(json.dumps(data, indent=2) + "\n")
    print(f"CBMC product passed {len(proofs)} assertions, reached {len(covers)} goals,"
          f" detected {len(mutations)} mutations")


if __name__ == "__main__":
    main(Path(sys.argv[1]) / "machines/ural1/ural1.c")
