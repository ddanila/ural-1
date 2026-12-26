"""Reproducible Ural comparison, replay and negative controls."""

import argparse
import hashlib
import json
import struct
import subprocess
from pathlib import Path

import devices
import media
from cases import ARITH, OPEN, SEED, U, arithmetic_cases, check, controls, validate
from compare import ALL, compare, matrix, participants
from restore import PIN, verify
from runners import BIN, COMMANDS, DAC, EM, run

OUT = Path("build/quorum")
EVIDENCE = json.loads(Path("evidence/readings.json").read_text())
EM_REV = "dbc8d26ac4fd760a90e571daaa72a971d3e6e750"


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def git(path, *args):
    return subprocess.check_output(["git", "-C", path, *args], text=True).strip()


def revisions():
    verify(BIN)
    rev = git(DAC, "rev-parse", "HEAD")
    check(git(".", "rev-parse", ":" + str(DAC)) == rev, "wrong dac-emulation pin")
    check(git(EM, "rev-parse", "HEAD") == EM_REV, "wrong EMURAL pin")
    return {
        "C": rev,
        "EMURAL": EM_REV,
        "Rattle": PIN,
        "RTL": git(".", "rev-parse", "HEAD:rtl"),
        "suite": git(".", "rev-parse", "HEAD"),
        "binary_sha256": {
            k: hashlib.sha256(Path(v[-1]).read_bytes()).hexdigest()
            for k, v in COMMANDS.items()
        },
    }


def damaged(case):
    """Flip one operand digit. The runner then calculates a wrong result."""
    program = [row.copy() for row in case["program"]]
    # For 15 change the leading digit of the loaded word, hence the count.
    row, bit = (program[-2], U >> 1) if program[-1][0] == "15" else (program[-1], U >> 2)
    row[1] = f"{int(row[1], 8) ^ bit:012o}"
    return dict(case, program=program)


def collect(case, fault=None):
    validate(case)
    traces = {}
    for name in participants(case):
        given = damaged(case) if fault == [name, "operand"] else case
        traces[name] = run(name, given, interrupt=fault == [name, "exit"])
        last = traces[name][-1]
        if fault == [name, "flip"]:
            last["s"] = f"{int(last['s'], 8) ^ 1:013o}"
        if fault == [name, "missing"]:
            del last["omega"]
    return {
        name: [{field: row.get(field) for field in ALL} for row in rows]
        for name, rows in traces.items()
    }


def judge(case, allowed, folder, fault=None):
    key = case["id"]
    traces = {}
    rec = {
        "id": key,
        "source": case["source"],
        "models": participants(case),
        "fields": {},
        "splits": [],
        "independent": bool(case["expected"]),
    }
    try:
        check(case["source"] in EVIDENCE, "unknown citation")
        traces = collect(case, fault)
        rec.update(compare(case, traces))
        known = allowed.get(key, {}).get("observations", [])
        check(rec["splits"] == known, "changed or unlisted observations")
        if case.get("reading"):
            rec.update(status="unresolved", reading=OPEN[case["reading"]])
        else:
            rec["status"] = "accepted" if rec["splits"] else "pass"
            if known:
                rec["reason"] = allowed[key]["reason"]
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        struct.error,
        OSError,
        subprocess.SubprocessError,
    ) as err:
        rec.update(status="failed", error=str(err))
    path = folder / "replay" / (key + ".json")
    rec["replay"] = str(path)
    rec["first"] = next(iter(rec["splits"]), None)
    save(
        path,
        {
            "protocol": 1,
            "case": case,
            "fault": fault,
            "status": rec["status"],
            "events": rec["splits"],
            "error": rec.get("error"),
            "observations": traces,
        },
    )
    if rec["first"] and not fault and not key.endswith("-prefix"):
        # Smallest temporal prefix reaching the first split. Keep the
        # original fixture untouched, even if a shorter one also fails.
        cut = rec["first"]["tact"]
        short = case.copy()
        if "program" in case:
            short = dict(
                case,
                program=case["program"][
                    : sum(r["done"] for r in traces["C"][: cut - 1]) + 1
                ],
            )
        else:
            short["limit"] = cut
        short.update(id=key + "-prefix", expected={})
        if len(short.get("program", [])) < len(case.get("program", [])) or (
            "program" not in case and cut < len(traces["C"])
        ):
            try:
                small = collect(short)
                reduced = compare(short, small)
                if reduced["splits"] and reduced["splits"][0] == rec["first"]:
                    save(
                        folder / "prefix" / path.name,
                        {
                            "protocol": 1,
                            "case": short,
                            "fault": None,
                            "status": rec["status"],
                            "events": reduced["splits"],
                            "observations": small,
                        },
                    )
            except (ValueError, subprocess.SubprocessError):
                pass
    return rec


def accepted():
    entries = json.loads(Path("evidence/disagreements.json").read_text())
    out = {}
    for row in entries:
        if row["id"].startswith(("workload-", "control-")):
            continue
        check(
            row["reason"]
            and row["source"]
            and row["observations"]
            and row["id"] not in out,
            "bad exception",
        )
        out[row["id"]] = row
    return out


def replay(path):
    data = json.loads(path.read_text())
    if data["protocol"] == 2:
        rec = devices.judge(data["case"], accepted(), OUT / "rerun", save)
        check(
            rec["status"] != "failed"
            and json.loads(Path(rec["replay"]).read_text())["observations"]
            == data["observations"],
            "device replay changed",
        )
        print(rec["id"], rec["status"], rec.get("first"))
        return
    check(data["protocol"] == 1, "unsupported replay")
    case = data["case"]
    validate(case)
    allowed = accepted()
    if case["id"].endswith("-prefix"):
        original = allowed.get(case["id"].removesuffix("-prefix"), {})
        if original:
            allowed[case["id"]] = {
                "reason": original["reason"],
                "observations": [
                    s
                    for s in original["observations"]
                    if s["tact"] <= len(data["observations"]["C"])
                ],
            }
    result = judge(case, allowed, OUT / "rerun", data.get("fault"))
    actual = json.loads(Path(result["replay"]).read_text())
    check(actual["observations"] == data["observations"], "replay trace changed")
    check(
        result["status"] == data["status"]
        and result["splits"] == data["events"]
        and result.get("error") == data.get("error"),
        "replay changed",
    )
    print(case["id"], result["status"], result.get("first") or result.get("error"))
    check(
        result["status"] != "failed" or data.get("fault"),
        "unregistered split reproduced",
    )


def negative():
    case = next(c for c in arithmetic_cases(0) if c["id"] == "thirteen-sixteenths")
    check(judge(case, {}, OUT)["status"] == "pass", "baseline failure")
    results = []
    for name in participants(case):
        for fault in ("flip", "missing", "exit"):
            rec = judge(
                dict(case, id=f"{name.lower()}-{fault}"),
                {},
                OUT / "negative",
                [name, fault],
            )
            check(
                rec["status"] == "failed"
                and not any(r["totals"] for r in matrix([rec]).values()),
                "fault escaped or gained coverage",
            )
            if fault == "flip":
                check(
                    rec["first"]["field"] == "s" and rec["first"]["tact"] == 5,
                    "wrong fault location",
                )
            if fault == "missing":
                check("missing omega" in rec["error"], "missing field escaped")
            if fault == "exit":
                check("runner stopped" in rec["error"], "stopped runner escaped")
            results.append(rec)
    for op in ARITH:
        name = f"seed-{SEED}-0-{op:02o}"
        case = next(c for c in arithmetic_cases(1) if c["id"] == name)
        for model in participants(case):
            rec = judge(
                dict(case, id=f"{model.lower()}-operand-{op:02o}"),
                {name: {}},
                OUT / "negative",
                [model, "operand"],
            )
            wrong = [
                s
                for s in rec["splits"]
                if s["op"] == f"{op:02o}"
                and s["values"].get(model) not in (None, s["expected"])
                and s["expected"] is not None
            ]
            check(
                rec["status"] == "failed"
                and wrong
                and not any(r["totals"] for r in matrix([rec]).values()),
                f"{model} arithmetic fault escaped in {op:02o}",
            )
            results.append(rec)
    save(OUT / "negative/report.json", results)
    print(f"Detected {len(results)} faults with zero credited fields")


def report(cases, models):
    counts = matrix(cases)
    unsupported = [
        r
        for r in cases
        if r["status"] in ("pass", "accepted") and not r.get("independent", True)
    ]
    lines = [
        "# Ural-1 measured observations",
        "",
        "Counts are agreeing / observed field comparisons over all subsets of each size. Unresolved fixtures and failures contribute zero. Formal proofs are separate.",
        "",
        "| Opcode | Status | Pairs | Triples | Quartets |",
        "|---|---|---:|---:|---:|",
    ]
    for op, row in counts.items():
        t = row["totals"]
        data = [f"{t[k]} / {t[k + '_seen']}" for k in ("two", "three", "four")]
        lines.append(f"| {op} | {row['status']} | " + " | ".join(data) + " |")
    lines.extend(
        [
            "",
            "## Open readings",
            "",
            *(f"- {k} — {v['reading']} / {v['previous']}" for k, v in OPEN.items()),
            "",
            f"Operand seed {SEED}",
            "",
            "## Participants",
            "",
            *(f"- {k} — {v}" for k, v in models.items()),
            "",
            "## Agreement without an independent result",
            "",
            "These scored fixtures have no final value from a book or an exact calculation. They show only that the models agree.",
            "",
            *(f"- {r['id']}" for r in unsupported),
            "",
            "## Cases and first differences",
            "",
        ]
    )
    for r in cases:
        detail = (
            r.get("error") or r.get("reason") or r.get("reading", {}).get("reading", "")
        )
        lines.append(
            f"- {r['id']} ({r['source']}, {', '.join(r['models'])}) — {r['status']} {detail}"
        )
        for cleared in r.get("cleared_r", []):
            if cleared["ambiguous"]:
                lines.append(
                    f"  Ambiguous cleared R sign at tact {cleared['tact']} — raw {cleared['raw']}"
                )
        if "replay" in r:
            lines.append(f"  [Replay](replay/{r['id']}.json) `{r.get('first')}`")
    save(
        OUT / "report.json",
        {
            "protocol": 1,
            "seed": SEED,
            "models": models,
            "evidence": EVIDENCE,
            "open_readings": OPEN,
            "opcodes": counts,
            "agreement_only": [r["id"] for r in unsupported],
            "cases": cases,
        },
    )
    (OUT / "report.md").write_text("\n".join(lines) + "\n")
    for status in ("pass", "accepted", "unresolved", "failed"):
        print(status, sum(r["status"] == status for r in cases))
    print("agreement only", len(unsupported))
    for r in cases:
        if r["status"] == "failed":
            print(r["id"], r.get("error"), r.get("first"))
    check(all(r["status"] != "failed" for r in cases), "unexpected differences")
    check(all(o["status"] != "untested" for o in counts.values()), "missing opcode")
    check(
        all(counts[f"{op:02o}"]["totals"]["four"] for op in ARITH),
        "arithmetic participant missing",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--replay", type=Path)
    mode.add_argument("--negative", action="store_true")
    mode.add_argument("--extended", action="store_true")
    args = parser.parse_args()
    models = revisions()
    if args.replay:
        return replay(args.replay)
    if args.negative:
        return negative()
    allowed = accepted()
    batch = [*arithmetic_cases(32 if args.extended else 8), *controls()]
    if not args.extended:
        # Keep every seeded product with different rounding in the short run.
        batch.extend(
            c
            for c in arithmetic_cases(32)
            if c["id"].startswith("seed-")
            and c["id"] in allowed
            and c["program"][-1][0] in ("05", "06")
            and int(c["id"].split("-")[2]) >= 8
        )
    check(len({c["id"] for c in batch}) == len(batch), "duplicate fixture")
    cases = [judge(case, allowed, OUT) for case in batch]
    cases.extend(devices.judge(c, allowed, OUT, save) for c in media.fixtures())
    report(cases, models)
    if args.extended:
        check(allowed.keys() <= {r["id"] for r in cases}, "stale exception")
    (OUT / "demo.json").write_bytes((OUT / "replay/one-seventh.json").read_bytes())


if __name__ == "__main__":
    main()
