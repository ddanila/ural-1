"""Check the extra tacts of the C trace and fold them into instructions.

ural1-run image.mem --max-tacts 20000 > image.jsonl
python3 quorum/tacts.py image.jsonl

EMURAL and the two projections have no idle tacts and run 30 in one. This
derives the expected tacts from evidence/control-and-drum.md without asking
the core, then returns rows that the other participants can be compared with.
"""

import json
import sys

from cases import check

EXTRA = {7: 4, 0o15: 2, 0o30: 2}
STATE = ("s", "r", "extra", "omega", "phi", "f")


def retry(store, fetch):
    """True if a store disturbs the fetch of the next command."""
    ahead = (store >> 1 & 511) - (fetch >> 1 & 511)
    return 0 <= ahead <= 27 or ahead <= -491


def wait(rows, following, keys, blocked):
    """Expected idle tact after the last working row of one instruction."""
    last = rows[-1]
    op = last["decoder"]
    if op == 0o23 and (keys << 1) >> (last["original"] & 7) & 1:
        return "skip"
    if op in (1, 3, 5, 7) and last["phi"] and not blocked:
        return "skip"
    if op in (0o15, 0o16) and last["writes"] and retry(last["writes"][0][0], following):
        return "retry"
    return "none"


def instructions(rows):
    """Complete instructions. A run cut off by its limit may leave a part."""
    part = []
    for row in rows:
        part.append(row)
        if row["done"]:
            yield part
            part = []


def verify(rows, keys, blocked):
    """Check one instruction and return its folded rows."""
    work = [r for r in rows if r["idle"] == "none"]
    idle = rows[len(work) :]
    op, origin = work[0]["decoder"], work[0]["origin"]
    if op == 0o31 or work[0]["device"]:
        check(not idle, "idle tact in a tape transfer")
        return work
    following = (origin + 1) % 2048
    check(all(r["origin"] == origin for r in rows), "idle tact changed its origin")
    check(all(r["decoder"] == op for r in work), "operation changed while running")
    check(len(work) == EXTRA.get(op, 1), f"{op:02o} takes {len(work)} tacts")
    expected = wait(work, following, keys, blocked)
    check(
        [r["idle"] for r in idle] == ([] if expected == "none" else [expected]),
        f"idle tacts after {origin:04o}, expected {expected}",
    )
    if op == 0o30:
        check(work[0]["pc"] == following, "30 must hold the counter")
        work = work[1:]
    if not idle:
        return work
    last, end = work[-1], idle[0]
    check(end["decoder"] == 0 and not end["writes"] and not end["io"], "idle tact acts")
    check(all(last[k] == end[k] for k in STATE), "idle tact changed a register")
    target = (following + 1) % 2048 if expected == "skip" else following
    check(last["pc"] == end["pc"] == target, "counter during an idle tact")
    check(expected == "skip" or last["command"] == 0, "register before a repeat")
    return [*work[:-1], {**last, **{k: end[k] for k in ("command", "stop", "done")}}]


def fold(rows, keys=0, blocked=False):
    return [r for part in instructions(rows) for r in verify(part, keys, blocked)]


def count(rows):
    kinds = [r["idle"] for r in rows]
    return dict(
        tacts=len(rows),
        stores=sum(
            bool(r["writes"]) and r["decoder"] in (0o15, 0o16) for r in rows
        ),
        repeats=kinds.count("retry"),
        skips=kinds.count("skip"),
        modifications=sum(r["decoder"] == 0o30 for r in rows) // 2,
    )


if __name__ == "__main__":
    for name in sys.argv[1:]:
        with open(name, encoding="utf-8") as f:
            trace = [json.loads(line) for line in f]
        fold(trace)
        print(name, *(f"{k} {v}" for k, v in count(trace).items()))
