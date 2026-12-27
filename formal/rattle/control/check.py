"""Check the executable and exported expressions against fixed control cases."""
import ast
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

from export import load

# Each line is a separate transition. Octal strings retain the book notation.
# PC, cmd, F, active, omega, key, modifier, overflow, response, stored
# -> PC, F, active, effective, stop
CASES = """
3777 000000 0000 0 0 0 000000 0 0 123456  0000 0000 0 123456 0
0100 214123 0000 0 0 0 000000 0 0 000000  0101 0000 0 000000 0
0100 214123 0000 0 1 0 000000 0 0 000000  0123 0000 0 000000 0
0100 224123 0000 0 0 0 000000 0 0 000000  0123 0000 0 000000 0
3777 230007 0000 0 0 1 000000 0 0 000000  0001 0000 0 000000 0
3777 230000 0000 0 0 1 000000 0 0 000000  0000 0000 0 000000 0
0100 250011 0000 0 0 0 000000 0 0 420111  0101 7766 1 420100 0
0100 254010 0000 0 0 0 000000 0 0 424110  0101 3767 1 424100 0
0100 240003 3776 1 0 0 000000 0 0 420111  0003 0000 1 414112 0
0100 240003 3775 1 0 0 000000 0 0 420111  0003 0000 0 420111 0
0100 240003 3774 1 0 0 000000 0 0 420111  0003 3776 1 420110 0
0100 240003 7776 1 0 0 000000 0 0 420111  0003 0000 0 420111 0
0100 240003 7775 1 0 0 000000 0 0 420111  0003 7776 1 420110 0
0100 250000 1413 1 0 0 000000 0 0 420111  0101 0000 0 420111 0
0100 254000 1413 1 0 0 000000 0 0 420111  0101 0000 0 420111 0
0100 250001 0000 0 0 0 000000 0 0 420111  0101 7776 1 420110 0
0100 240003 7777 1 0 0 000000 0 0 420111  0101 0000 0 420111 0
0100 000000 3777 1 0 0 000000 0 0 420111  0101 0000 0 420111 0
0100 240003 0000 0 0 0 000000 0 0 420111  0101 0000 0 420111 0
0100 300001 0000 0 0 0 502360 0 0 544130  0101 0000 0 441550 0
0100 000000 1413 1 0 0 000000 0 0 426430  0101 1413 1 424044 0
0100 250011 0000 0 0 0 000000 0 0 420001  0101 7766 1 417770 0
0303 076242 0000 0 0 0 000000 1 2 027304  0305 0000 0 027304 2
0303 076242 0000 0 0 0 000000 1 1 220320  0304 0000 0 220320 0
0303 076242 0000 0 0 0 000000 1 0 027304  0305 0000 0 027304 0
3777 370001 0000 0 0 0 000000 0 0 000000  0000 0000 0 000000 1
"""
inputs = "pc cmd f active omega key modifier overflow response stored".split()
outputs = "nextpc nextf nextactive effective stop".split()
rows = [tuple(int(v, 8) for v in line.split()) for line in CASES.strip().splitlines()]
data = b"".join(struct.pack("<10Q", *row[:10]) for row in rows)
result = subprocess.run([sys.argv[1]], input=data, capture_output=True, check=True)
assert len(result.stdout) == 40 * len(rows)

definitions = load()


def evaluate(node, env):
    def value(child):
        return evaluate(child, env)

    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Call):
        params, body = definitions[node.func.id]
        return evaluate(body, dict(zip(params, map(value, node.args), strict=True)))
    if isinstance(node, ast.IfExp):
        return value(node.body if value(node.test) else node.orelse)
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And):
        return all(map(value, node.values))
    if isinstance(node, ast.Compare) and isinstance(node.ops[0], ast.LtE):
        return value(node.left) <= value(node.comparators[0])
    if isinstance(node, ast.BinOp):
        x, y = value(node.left), value(node.right)
        if isinstance(node.op, ast.Add):
            return x + y
        if isinstance(node.op, ast.Sub):
            return max(0, x - y)
        if isinstance(node.op, ast.Mult):
            return x * y
        if isinstance(node.op, ast.FloorDiv):
            return x // y
        if isinstance(node.op, ast.Mod):
            return x % y
    raise ValueError(ast.dump(node))


for row, observed in zip(rows, struct.iter_unpack("<5Q", result.stdout)):
    args = dict(zip(inputs, row))
    exported = tuple(evaluate(definitions[name][1], args) for name in outputs)
    if observed != row[10:] or exported != row[10:]:
        raise ValueError((row, observed, exported))

base = Path(__file__).resolve().parent
spec = (base / "specs/Lib.antt").read_text()
contracts = re.findall(r"#\[total\]\s+pub fn (\w+)", (base / "src/transition.rt").read_text())
laws = {name: desc for desc, name in re.findall(r"^-- (.+)\npub (\w+) :", spec, re.M)}
assert contracts == list(definitions)
assert list(laws) == re.findall(r"^pub (\w+) :", spec, re.M) and laws
report = base.parents[2] / "build/verification/rattle.json"
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text(json.dumps(dict(laws=laws, contracts=contracts, examples=len(rows)), indent=2) + "\n")
print(f"{len(laws)} laws, {len(contracts)} contracts and {len(rows)} examples")
