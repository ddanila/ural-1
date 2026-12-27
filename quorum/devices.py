"""Align logical I/O and terminal observations across different group schedules."""

import json
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

from cases import OPEN, SIGN, U, check, octal
from runners import COMMANDS, invoke


def observe(name, c):
    external = name == "EMURAL"
    with tempfile.TemporaryDirectory() as work:
        base = Path(work)
        source = base / ("input.mem" if c["deck"].startswith("entry ") else "input.upt")
        source.write_text(c["deck"])
        dump = base / "drum"
        log = base / "trace"
        tape = base / "old.umt"
        out = base / "new.umt"
        limit = c.get("limit", 25000)
        check(0 < limit <= 25000, "unsafe device budget")
        args = [*COMMANDS[name], source, "--max-tacts", str(limit), "--dump-drum", dump]
        if external:
            args += ["--trace", log]
        if "tape" in c:
            tape.write_text(c["tape"])
            args += ["--magnetic", tape]
        if c.get("write"):
            args += ["--magnetic-write", "--dump-magnetic", out]
        for pc in c.get("resume", []):
            args += ["--resume-at", pc]
        proc = invoke(name, args, False)
        check(
            proc.returncode in ((0, 2, 3) if external else (0,)),
            proc.stderr or "runner failure",
        )
        drum = dump.read_text().splitlines()[1:]
        check(
            len(drum) == 2048
            and all(s.startswith(f"{a:04o} ") for a, s in enumerate(drum)),
            "incomplete drum",
        )
        result = {
            "drum": [octal(int(s.split()[1], 8), 18) for s in drum],
            "halts": [],
            "zones": [],
            "commits": [],
            "printer": [],
        }
        if c.get("write") or "tape" in c:
            result["medium"] = (out if c.get("write") else tape).read_text()
        transfers = []
        if c["source"] == "Z19":
            result["holds"] = []
        if c["id"] == "interrupted":
            result["staged"] = 0
        if external:
            transferring = False
            full = False
            final = json.loads(proc.stdout)
            result.update(
                pc=final["pc"],
                r=final["R"],
                printer=final["printer"],
                stop=final["reason"],
            )
            if final["reason"] == "tape" and final["tapeError"] == 7:
                result["stop"] = "protected"
            if final["reason"] == "tape" and final["tapeError"] == 1:
                result["stop"] = "media-error"
            for line in log.read_text().splitlines():
                _tick, event, *rest = line.split()
                if event == "magnetic-data" and "staged" in result:
                    result["staged"] += 2
                if event == "state":
                    if (
                        "holds" in result
                        and rest[2] == "31"
                        and rest[0] in ("4", "10")
                        and rest[6] in ("4", "5", "6")
                    ):
                        point = [rest[0], rest[1]]
                        if point not in result["holds"]:
                            result["holds"].append(point)
                    transferring = int(rest[6], 8) == 6 and rest[2] == "31"
                if event == "write" and transferring:
                    address = int(rest[0], 8)
                    value = int(rest[1], 8)
                    if full:
                        transfers.extend(
                            [[address, value >> 18], [address + 1, value & 0o777777]]
                        )
                    else:
                        transfers.append(
                            [address, value & 0o777777 if address % 2 else value >> 18]
                        )
                if (
                    event == "execute"
                    and not transferring
                    and int(rest[1], 8) >> 12 & 31 == 0o31
                ):
                    full = bool(int(rest[1], 8) & 0o4000)
                if event == "halt":
                    result["halts"].append(f"{int(rest[0], 8):04o}")
                if event in ("seek", "magnetic-seek"):
                    result["zones"].append(f"{int(rest[0], 8):04o}")
                if event == "magnetic-commit":
                    result["commits"].append(f"{int(rest[0], 8):04o}")
            timing = final["tacts"]
        else:
            timing = 0
            active = False
            for line in proc.stdout.splitlines():
                row = json.loads(line)
                timing += 1
                if "staged" in result:
                    result["staged"] = row["progress"]
                if "holds" in result and row["device"] == 1 and row["pc"] in (4, 8):
                    point = [f"{row['pc']:o}", f"{row['command']:o}"]
                    if point not in result["holds"]:
                        result["holds"].append(point)
                if active:
                    transfers.extend(row["writes"])
                if row["stop"] == "halt":
                    result["halts"].append(octal(row["origin"], 11))
                if row["device"] and not active:
                    result["zones"].append(octal(row["zone"], 12))
                active = bool(row["device"])
                if row["committed"]:
                    result["commits"].append(octal(row["zone"], 12))
                for kind, x in row["io"]:
                    check(kind in ("feed", "print"), "unexpected output")
                    result["printer"].append("" if kind == "feed" else octal(x, 36))
            check(row["stop"] != "none" or timing == limit, "incomplete tape trace")
            result.update(
                pc=octal(row["pc"], 11),
                r=octal(row["r"], 36),
                stop="limit" if row["stop"] == "none" else row["stop"],
            )
        result["input"] = [[octal(a, 11), octal(x, 18)] for a, x in transfers]
        if "staged" in result:
            # One runner spends an extra tact on search. Compare the
            # interrupted state and retain exact progress as timing data.
            staged = result.pop("staged")
            timing = {"tacts": timing, "staged_halves": staged}
            result["partial"] = 0 < staged < 6
        return result, timing


def verify(c, result):
    for key in ("pc", "output", "stop", "printer"):
        expected = c.get(key, {"stop": "halt", "printer": []}.get(key))
        if expected is not None:
            check(
                result["medium" if key == "output" else key] == expected,
                "unexpected " + key,
            )
    if c["id"] == "interrupted":
        check(result["partial"] and not result["commits"], "interrupt within zone")
    if c["id"].startswith("record-"):
        check(len(set(result["commits"])) == 21, "incomplete recording")
    if c["source"] == "Z19":
        check(
            result["holds"]
            == [["4", "10003"], ["4", "1723"], ["10", "10004"], ["10", "7402"]],
            "third line hold",
        )
        check(result["zones"] == ["0002", "0003", "0004"], "punched sequence")
        check(
            result["drum"][2:9]
            == ["310011", "010003", "001723", "000000", "315724", "010004", "007402"],
            "bootstrap",
        )
        check(
            "".join(result["drum"][0o1724:0o1726]) == "623355045031", "decimal packing"
        )
    if c["source"] == "M262":
        check(result["halts"][:-1] == c["resume"], "operator stops")
        check(
            result["zones"][-7:]
            == ["0011", "0176", "0006", "0011", "0173", "0170", "0177"],
            "magnetic sequence",
        )
        d = result["drum"]
        words = [int(a + b, 8) for a, b in zip(d[::2], d[1::2])]
        for i in range(96):
            expected = ((16 + 48 * i) % 127 or 127) << 28
            check(
                abs(words[0o640 + i] - expected) <= 2, f"fraction {i} outside two units"
            )
        if c["id"] == "load-printed":
            check(result["r"] == "400000000000", "printed tape must fail at minus zero")
        if c["id"] == "load-runnable":
            # 26 end-around carry includes the six extra positions.
            total = sum(U - x if x >= U else x for x in words[:-1])
            s = (64 * total % ((1 << 43) - 1)) >> 6
            # Digits follow the sign. The stored sign is the overflow place.
            digits = (SIGN - s if s >> 36 else s) % U
            stored = (s >> 35 & 1) * U + digits
            check(
                words[-1] == int(result["r"], 8) == stored,
                "independent drum checksum",
            )


def judge(c, allowed, folder, save):
    observations = {}
    timing = {}
    key = c["id"]
    check(key.isascii() and key.replace("-", "").isalnum(), "invalid replay id")
    rec = {
        "id": key,
        "models": ["C", "EMURAL"],
        "source": c["source"],
        "fields": {},
        "splits": [],
        "tacts": timing,
    }
    try:
        for name in rec["models"]:
            observations[name], timing[name] = observe(name, c)
        a, b = observations.values()
        for field in sorted(set(a) | set(b)):
            pairs = (
                zip(a[field], b[field], strict=True)
                if field == "drum"
                else [(a[field], b[field])]
            )
            for i, (x, y) in enumerate(pairs):
                if x != y:
                    rec["splits"].append(
                        {
                            "field": f"drum[{i:04o}]" if field == "drum" else field,
                            "values": {"C": x, "EMURAL": y},
                        }
                    )
        for result in observations.values():
            verify(c, result)
        check(
            rec["splits"] == allowed.get(key, {}).get("observations", []),
            "changed or unlisted device split",
        )
        if c.get("reading"):
            rec.update(status="unresolved", reading=OPEN[c["reading"]])
        else:
            rec["status"] = "accepted" if rec["splits"] else "pass"
            if rec["splits"]:
                rec["reason"] = allowed[key]["reason"]
        # One observation per device boundary field. Drum contents count once.
        rec["fields"]["31"] = {
            f: Counter(two=int(a[f] == b[f]), two_seen=1, C=1, EMURAL=1) for f in a
        }
    except (
        ValueError,
        OSError,
        KeyError,
        IndexError,
        subprocess.SubprocessError,
    ) as err:
        rec.update(status="failed", error=str(err))
    path = folder / "replay" / (key + ".json")
    rec["first"] = next(iter(rec["splits"]), None)
    rec["replay"] = str(path)
    save(path, {"protocol": 2, "case": c, "result": rec, "observations": observations})
    return rec
