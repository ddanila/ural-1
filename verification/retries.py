"""Count the extra tacts of the instruction read lockout in C runner traces.

ural1-run image.mem --max-tacts 20000 > image.jsonl
python3 verification/retries.py image.jsonl

The rule is an estimate from the description, vol. III pp. 12, 15, 182-184.
See evidence/control-and-drum.md. It is a measurement, not a machine model.
"""

import json
import sys

SLOT = 1873 / 512  # microseconds between С2048 pulses, evidence/timing.md
GAP = 22 / SLOT  # pause between two groups of 512, in slots
LOCKOUT = 100 / SLOT


def retry(store, fetch):
    """True if the fetch falls within the lockout after a drum write.

    The address counters count up to overflow, so a higher address passes the
    heads earlier. The low bit selects rows, not a position along a row.
    """
    ahead = (store >> 1 & 511) - (fetch >> 1 & 511)
    return 0 <= ahead <= LOCKOUT or ahead + 512 + GAP <= LOCKOUT


def count(lines):
    tacts = stores = retries = 0
    for line in lines:
        event = json.loads(line)
        tacts += 1
        if event["done"] and event["writes"] and event["decoder"] in (0o15, 0o16):
            stores += 1
            retries += retry(event["writes"][0][0], event["pc"])
    return tacts, stores, retries


if __name__ == "__main__":
    # Fig. 12.28 draws both cases.
    assert retry(0o110, 0o100) and not retry(0o200, 0o101)
    for name in sys.argv[1:]:
        with open(name, encoding="utf-8") as f:
            print(name, "tacts %d, stores %d, retries %d" % count(f))
