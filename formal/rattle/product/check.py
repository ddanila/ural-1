"""Check the frozen wire layout and inventory the independently compiled target."""

import json
from pathlib import Path
import re
import struct
import subprocess
import sys

root = Path("product")
contracts = re.findall(
    r"^#\[total\]\npub fn (\w+)", (root / "src/partial.rt").read_text(), re.M
)
laws = re.findall(r"^pub (\w+) :", (root / "specs/Lib.antt").read_text(), re.M)
if len(set(contracts)) != 7 or len(set(laws)) != 11:
    raise ValueError((contracts, laws))

# T44 table 8.2 and T45 p.43, followed by two positive tie witnesses.
cases = [(0, 0o527000000032, 0o250000000002), (0, 1 << 34, 1), (0, (1 << 34) - 1, 1)]
data = b"".join(struct.pack("<3Q", *case) for case in cases)
out = subprocess.check_output([sys.argv[1]], input=data)
worked, tie, below = struct.iter_unpack("<106Q", out)
if [i + 2 for i, b in enumerate(worked[1:105:3]) if b] != [2, 4, 6, 35]:
    raise ValueError("table 8.2 signal order")
if worked[-2:] != (0o170671777775620, 0o170671777775577):
    raise ValueError("T45 accumulator or correction")
if tie[-2:] != (32, 64) or below[-2:] != (31, 0):
    raise ValueError("guard threshold")
report = Path("../../build/verification/product-rattle.json")
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text(
    json.dumps(dict(contracts=contracts, laws=laws, examples=len(cases)), indent=2)
    + "\n"
)
print(len(laws), "product laws,", len(contracts), "contracts,", len(cases), "examples")
