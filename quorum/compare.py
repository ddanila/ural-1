"""Pure comparison of normalized observations, independent of all adapters."""

from collections import Counter
from itertools import combinations

from cases import DURATION, SIGN, WIDTH, U, check, octal, validate

COUNT = ("two", "three", "four")
ALL = (*WIDTH, "done", "stop", "writes", "io")


def participants(case):
    return ["C", "EMURAL"] + (["RTL", "Rattle"] if "program" in case else [])


def count(votes):
    # All subsets of each size. A 3–1 split has three agreeing pairs,
    # one agreeing triple and no agreeing quartet.
    result = {}
    for n, key in enumerate(COUNT, 2):
        groups = list(combinations(votes.values(), n))
        result[key] = sum(all(x == g[0] for x in g) for g in groups)
        result[key + "_seen"] = len(groups)
    return result


def compare(case, traces):
    img = validate(case)
    names = participants(case)
    check(set(names) == set(traces), "missing runner")
    lengths = {k: len(rows) for k, rows in traces.items()}
    check(
        len(set(lengths.values())) == 1 and 0 < lengths["C"] <= img["limit"],
        f"tact counts {lengths}",
    )
    fields = {}
    splits = []
    raw = []
    checks = []
    events = []
    cmd = int(img["image"].get(img["entry"], "000000"), 8)
    pc = img["entry"]
    program = case.get("program")
    i = phase = 0
    for tick in range(lengths["C"]):
        rows = {k: traces[k][tick] for k in names}
        phase += 1
        op = (cmd >> 12) & 31
        tag = octal(op, 5)
        complete = phase == DURATION.get(op, 1)
        if program:
            check(i < len(program) and program[i][0] == tag, "arithmetic decode")
        event = {"tact": tick + 1, "op": tag, "phase": phase}
        events.append(event)
        for name, row in rows.items():
            required = ["s", "r", "omega", "phi"]
            if name != "EMURAL":
                required.append("extra")
            if name in ("C", "EMURAL"):
                required.extend(["pc", "command", "f", "done", "stop", "writes", "io"])
            if op == 0o15 and complete:
                required.append("writes")
            for key in required:
                check(row.get(key) is not None, f"{name} missing {key} at {tick + 1}")
        for key in ALL:
            votes = {n: r[key] for n, r in rows.items() if r.get(key) is not None}
            if not votes:
                continue
            if key == "r" and complete and op in (5, 6, 7):
                normalized = {
                    n: "000000000000" if x == "400000000000" else x
                    for n, x in votes.items()
                }
                raw.append(
                    {
                        **event,
                        "raw": votes,
                        "reported": normalized,
                        "ambiguous": "400000000000" in votes.values(),
                    }
                )
                votes = normalized
            expected = None
            if key == "done":
                expected = int(complete)
            if not complete and key == "pc":
                expected = pc
            if not complete and key == "command":
                expected = octal(cmd, 18)
            if program and complete:
                if key == "pc":
                    expected = octal(int(pc, 8) + 1, 11)
                if key == "stop":
                    expected = "none"
                if op in (2, 0o17):
                    operand = int(program[i][1], 8)
                    if key == "r":
                        expected = octal(operand, 36)
                    if op == 2 and key == "s":
                        expected = octal(
                            SIGN - (operand - U) if operand >= U else operand, 37
                        )
            if tick == lengths["C"] - 1:
                expected = case["expected"].get(key, expected)
            if key == "io" and op == 0o32 and "printed" in case["expected"]:
                expected = [["print", case["expected"]["printed"]]]
            if expected is not None:
                checks.append([tick + 1, key, expected])
            if any(x != next(iter(votes.values())) for x in votes.values()) or (
                expected is not None and any(x != expected for x in votes.values())
            ):
                splits.append(
                    {**event, "field": key, "values": votes, "expected": expected}
                )
            if not case.get("reading"):
                tally = fields.setdefault(tag, {}).setdefault(key, Counter())
                tally.update(count(votes))
                tally.update(votes.keys())
        if complete:
            i += 1
            phase = 0
        pc = rows["C"]["pc"]
        cmd = int(rows["C"]["command"], 8)
    if program:
        check(i == len(program) and not phase, "incorrect tact boundary")
    elif not case["id"].endswith("-prefix"):
        check(
            rows["C"]["stop"] != "none" or case["expected"].get("stop") == "none",
            "CPU case did not stop",
        )
    return {
        "events": events,
        "fields": fields,
        "splits": splits,
        "cleared_r": raw,
        "checks": checks,
    }


def matrix(records):
    out = {
        f"{i:02o}": {
            "status": "untested",
            "fields": {},
            "totals": Counter(),
        }
        for i in range(32)
    }
    for rec in records:
        if rec["status"] in ("failed", "unresolved"):
            continue
        for op, fields in rec["fields"].items():
            entry = out[op]
            entry["status"] = "tested"
            for field, tally in fields.items():
                entry["fields"].setdefault(field, Counter()).update(tally)
                entry["totals"].update(tally)
    return out
