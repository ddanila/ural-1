"""Run the same historical decks on both full machines, with independent checks."""

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import era_apps as apps
import era_exercises as ex
import era_job
import pfk
import standard
import smolnikov as sm
import ural

sys.path[:0] = ["tests", "quorum"]
from standard_jobs import inputs, decode
from runners import counter

OUT = Path("build/workloads")
CORE = Path("third_party/dac-emulation")
EM = Path(os.environ.get("EMURAL", "../emural"))
MODELS = {"C": CORE / "build/ural1-run", "EMURAL": EM / "build/ural-run"}
FIELDS = "reason pc phi omega S R counter command magnetic_reads printer".split()
EVENTS = {"seek": "punch", "magnetic-read": "play", "magnetic-commit": "record"}
DEMO = {"demo": "000012000000", "polynomial": "200000000101", "sqrt": "200000000000"}


def save(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def observe(model, args, folder):
    cmd = [MODELS[model], *args]
    trace = folder / model
    if model == "C":
        cmd += ["--summary", "--checkpoints", trace]
    else:
        cmd += ["--trace", trace]
    state = json.loads(subprocess.check_output(cmd, timeout=60))
    require(
        state["reason"] == "halt" and not state["phi"] and not state.get("tapeError"),
        state,
    )
    if model == "EMURAL":
        state["counter"] = f"{counter(int(state['counter'], 8)):04o}"
    if model == "C":
        events = [
            [r["event"], r["zone"]] for r in map(json.loads, trace.open()) if r["zone"]
        ]
    else:
        events = [
            [EVENTS[e], f"{int(z, 8):04o}"]
            for e, z in re.findall(
                r"^\d+ (seek|magnetic-read|magnetic-commit) ([0-7]+) ",
                trace.read_text(),
                re.M,
            )
        ]
    return dict(
        events=events,
        **{k: state[k] for k in FIELDS},
        instructions=state["instructions"],
        tacts=state["tacts"],
    )


class Pair:
    def __init__(self, path):
        self.path = path
        self.runs = []
        self.first = None
        self.splits = []
        self.inputs = []

    def __call__(self, args):
        src = args[0]
        run = dict(stage=src.name, sha256=digest(src))
        if "--magnetic" in args:
            run["medium"] = digest(args[args.index("--magnetic") + 1])
        self.inputs.append(
            dict(
                deck=src.read_text(),
                tape=args[args.index("--magnetic") + 1].read_text()
                if "--magnetic" in args
                else None,
                budget=int(args[args.index("--max-tacts") + 1]),
                stop_phi="--stop-phi" in args,
                recording="--dump-magnetic" in args,
            )
        )
        self.runs.append(run)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for model in MODELS:
                state = run[model] = observe(model, args, folder)
                for flag in ("--dump-magnetic", "--dump-drum"):
                    if flag in args:
                        file = args[args.index(flag) + 1]
                        state[flag[7:]] = digest(file)
            for key, value in run["C"].items():
                other = run["EMURAL"][key]
                if key not in ("instructions", "tacts") and value != other:
                    self.splits.append(
                        dict(
                            run=len(self.runs),
                            stage=src.name,
                            field=key,
                            C=value,
                            EMURAL=other,
                        )
                    )
                    if not self.first:
                        self.first = [len(self.runs), src.name, key]
                        if isinstance(value, list):
                            self.first.append(
                                next(
                                    (
                                        i
                                        for i, (a, b) in enumerate(zip(value, other))
                                        if a != b
                                    ),
                                    min(len(value), len(other)),
                                )
                            )
        return run["EMURAL"]

    def machine(self, pc, mem, zones, name):
        path = self.path / name
        path.write_text((ural.tape if path.suffix == ".upt" else ural.image)(pc, mem))
        args = [path, "--max-tacts", "20000", "--dump-drum", path.with_suffix(".final")]
        if zones:
            tape = path.with_suffix(".umt")
            tape.write_text(pfk.media(zones))
            args.extend(["--magnetic", tape])
        return self(args)


FUNCTIONS = dict(
    sqrt=math.sqrt,
    cbrt=math.cbrt,
    sincos=lambda x: math.sin(math.tau * x),
    tan=math.tan,
    log32=lambda x: math.log(x) / 32,
    exp4=lambda x: math.exp(x) / 4,
    atan=math.atan,
    asin2=lambda x: math.asin(x) / 2,
    ln=math.log,
)
FUNCTIONS.update({"sincos-fp": math.sin, "exp-fp": math.exp, "asin-fp": math.asin})


def routine(p, name):
    x = 0.125
    arg = inputs(name, x)
    if name.startswith("from-decimal"):
        arg = (0o022240000000, 0 if name.endswith("-fp") else None)
    if "decimal" in name:
        expected = x
    else:
        expected = FUNCTIONS[name if name in FUNCTIONS else name.removesuffix("-fp")](x)
    errors = []
    values = {}
    for mode, base in [
        ("direct.mem", 0o1200),
        ("program.upt", 0o600),
        ("reload.upt", 0o600),
    ]:
        job = standard.job(name, *arg, base=base, magnetic=mode == "reload.upt")
        p.machine(*job, mode)
        for model in MODELS:
            state = p.runs[-1][model]
            require(job[1][int(state["pc"], 8) - 1] == 0o370000, state)
            words = [int(s, 8) for s in state["printer"]]
            if name.startswith("to-decimal"):
                require(
                    ([words[0] % sm.UNIT, words[1]] if len(words) == 2 else words)
                    == ([0] if name.endswith("-fp") else []) + [0o022240000000],
                    state,
                )
                value = x
            else:
                value = decode(words)
            err = abs(value - expected)
            values[model] = value
            errors.append(err)
            require(
                err
                <= (
                    2 / sm.UNIT
                    if name.startswith(("sqrt", "cbrt", "from-decimal"))
                    else 2e-8
                ),
                state,
            )
    return dict(input=x, expected=expected, observed=values, max_error=max(errors))


def relocate(p, name):
    zones = pfk.sources(name)
    zone, length = pfk.ROUTINES[name]
    h = zones[zone]
    for base in (0o100, pfk.PFK - len(h), 0o1200):
        for direct in (True, False):
            mode = f"base{base:04o}.mem" if direct else f"base{base:04o}.upt"
            state = p.machine(
                *pfk.job(name, base, zones, direct), {} if direct else zones, mode
            )
            mem = ural.parse((p.path / f"base{base:04o}.final").read_text())[1]
            want = sm.relocate(h, length, base)
            require(all(mem[a] == v for a, v in want.items()), name)
            require([mem[base + i] for i in range(length, len(h))] == h[length:], name)
            require(state["pc"] == ("0041" if name == "log32" else "0034"), state)
            require(
                state["printer"] == (["405427103002"] if name == "log32" else []), state
            )
    return dict(
        input=f"zone {zone:04o}",
        expected="relocated body, unchanged mask and trailer",
        observed=f"{len(h)} halves checked at 0100, {pfk.PFK - len(h):04o}, 1200",
    )


def translator(p, name):
    root = Path("examples/era")
    data = root / (name + ".asm")
    era_job.build(
        root / (name + ".era"),
        p.path,
        p,
        data if data.exists() else None,
        "sqrt@1200" if name == "sqrt" else None,
    )
    require(
        (p.path / "program.umt").read_bytes() == (p.path / "native.umt").read_bytes(),
        "recording mismatch",
    )
    for mode in ("program.mem", "program.upt", "reload.upt"):
        state, mem = apps.execute(p, p.path, mode)
        require(state["printer"] == [DEMO[name]], state)
    return dict(input=name + ".era", expected=DEMO[name], observed=state["printer"][0])


def cases():
    with open("library/catalogue.csv") as f:
        book = {r["id"]: r for r in csv.DictReader(f)}
    for prefix, names, fn in [
        ("lib", standard.NAMES, routine),
        ("pfk", pfk.ROUTINES, relocate),
        ("era", DEMO, translator),
    ]:
        for name in names:
            if prefix == "era":
                title, source, variant = "Эра · " + name, "Y166–196", "reconstruction"
            else:
                row = book[name]
                title = ("ПФК · " if prefix == "pfk" else "") + row["function"]
                source = ("M259–263 + " if prefix == "pfk" else "") + "M" + row["scans"]
                variant = "corrected" if name in pfk.CORRECTIONS else "printed"
            yield (
                prefix + "-" + name,
                title,
                source,
                variant,
                lambda p, fn=fn, name=name: fn(p, name),
            )
    with open("reference/books/applications.csv") as f:
        for row in csv.DictReader(f):
            key, name = row["id"], row["implementation"]
            source = "Y" + row["first_scan"] + "–" + row["last_scan"]
            if key.startswith("E"):
                for v in ex.variants(key):
                    yield (
                        key + "-" + v,
                        row["algorithm"],
                        source,
                        v,
                        lambda p, k=key, v=v: chapter(p, k, v),
                    )
            else:
                for v in [apps.DEFAULT[name]] + (
                    ["symmetric"] if name == "weights" else []
                ):
                    yield (
                        name + ("-symmetric" if v == "symmetric" else ""),
                        key + " · " + row["algorithm"],
                        source,
                        v,
                        lambda p, k=name, v=v: chapter(p, k, v),
                    )


def chapter(p, k, v):
    if k.startswith("E"):
        d = ex.dataset(k, v)
        r = ex.build(k, d, p.path, p, v)
    else:
        d = json.loads((apps.ROOT / k / (v + ".json")).read_text())
        r = apps.build(k, d, p.path, p)
    expected = r["reference"] or apps.era_oracle.lookup(d)
    observed = r["decoded"] or r["printed_values"]
    if p.first:
        # Recheck the independent oracle on C's own output when results differ.
        def native(args):
            return json.loads(
                subprocess.check_output([MODELS["C"], "--summary", *args], timeout=60)
            )

        if k.startswith("E"):
            c = ex.build(k, d, p.path / "C", native, v)
        else:
            c = apps.build(k, d, p.path / "C", native)
        observed = {"C": c["decoded"], "EMURAL": observed}
        expected = {"C": c["reference"], "EMURAL": expected}
    return dict(input=d, expected=expected, observed=observed)


LIVE = """lib-sqrt lib-cbrt lib-log32 lib-sincos pfk-log32 era-demo era-polynomial era-sqrt
production square lookup E01-standard E14-standard E15-minus-prime E30-standard E31-standard""".split()


def revision(folder):
    return subprocess.check_output(
        ["git", "-C", folder, "rev-parse", "HEAD"], text=True
    ).strip()


def replay(data, accepted):
    # Recreate only the supported runner options, even for an external replay.
    key = data["id"]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        pair = Pair(path)
        require(data["runs"] and data["protocol"] == 1, "invalid workload replay")
        for run, src in zip(data["runs"], data["inputs"], strict=True):
            name = run["stage"]
            require(re.fullmatch(r"[a-z0-7]+\.(mem|upt)", name), "invalid stage")
            deck = path / name
            deck.write_text(src["deck"])
            require(0 < src["budget"] <= 60000000, "invalid budget")
            args = [deck, "--max-tacts", str(src["budget"])]
            if src["stop_phi"]:
                args.append("--stop-phi")
            if src["recording"]:
                args.extend(
                    ["--magnetic-write", "--dump-magnetic", path / "recorded.umt"]
                )
            else:
                args.extend(["--dump-drum", path / "out.mem"])
            if src["tape"] is not None:
                tape = path / "play.umt"
                tape.write_text(src["tape"])
                args.extend(["--magnetic", tape])
            pair(args)
            require(pair.runs[-1] == run, "replay inputs or observations changed")
        require(pair.splits == data["splits"] == accepted.get(key, []), "changed split")
        print(key, len(pair.runs), "stages reproduced", pair.first or "match")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--case")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--replay", type=Path)
    args = parser.parse_args()
    require(sys.flags.optimize == 0, "checks require Python assertions")
    meta = dict(C=revision(CORE), EMURAL=revision(EM), suite=revision("."))
    require(
        meta["EMURAL"] == "dbc8d26ac4fd760a90e571daaa72a971d3e6e750", "wrong EMURAL pin"
    )
    require(
        meta["C"]
        == subprocess.check_output(
            ["git", "rev-parse", ":" + str(CORE)], text=True
        ).strip(),
        "wrong C pin",
    )
    accepted = {
        r["id"][9:]: r["observations"]
        for r in json.loads(Path("evidence/disagreements.json").read_text())
        if r["id"].startswith("workload-")
    }
    if args.replay:
        return replay(json.loads(args.replay.read_text()), accepted)
    rows = []
    failures = []
    for key, title, source, variant, fn in cases():
        if args.case and args.case != key or args.smoke and key not in LIVE:
            continue
        path = OUT / key
        path.mkdir(parents=True, exist_ok=True)
        pair = Pair(path)
        try:
            result = fn(pair)
            row = dict(
                id=key,
                title=title,
                source=source,
                variant=variant,
                **result,
                models=list(MODELS),
                revisions=meta,
                first_divergence=pair.first,
                checkpoints=key + "/runs.json",
                replay="make workload ID=" + key,
            )
            rows.append(row)
            save(path / "row.json", row)
            record = dict(
                protocol=1,
                id=key,
                source=source,
                revisions=meta,
                inputs=pair.inputs,
                runs=pair.runs,
                splits=pair.splits,
            )
            save(path / "replay.json", record)
            require(pair.splits == accepted.get(key, []), "changed or unlisted split")
            print(key, pair.first or "match", flush=True)
        except Exception as e:
            failures.append(key)
            print("ERROR", key, str(e)[:250], flush=True)
        finally:
            save(path / "runs.json", pair.runs)
    require(not failures, "failed workloads: " + str(failures))
    require(rows, "unknown workload")
    if not args.case:
        if not args.smoke:
            require(
                len(rows) == 105 and len({r["id"] for r in rows}) == 105,
                "incomplete inventory",
            )
            require(set(accepted) <= {r["id"] for r in rows}, "stale split")
        dest = OUT / ("smoke.json" if args.smoke else "matrix.json")
        save(dest, rows)
        text = [
            "# Historical workloads",
            "",
            "| Job | Source | Models | Expected | First difference | Replay |",
            "|---|---|---|---|---|---|",
        ]
        for r in rows:
            expected = json.dumps(r["expected"], ensure_ascii=False)
            text.append(
                f"| [{r['id']}]({r['id']}/row.json) | {r['source']} | C, EMURAL | {expected[:75]}{'…' if len(expected) > 75 else ''} | {r['first_divergence'] or '—'} | `{r['replay']}` |"
            )
        dest.with_suffix(".md").write_text("\n".join(text) + "\n")


if __name__ == "__main__":
    main()
