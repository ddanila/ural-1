"""Reproduce the fork-only, independent CPU fixes on both upstream layouts."""

import json
import os
from pathlib import Path
from subprocess import check_output, run
from tempfile import TemporaryDirectory

pins = json.loads(Path("verification/upstream.json").read_text())
repo = Path(os.environ.get("EMURAL_FIXES", "../emural")).resolve()
dest = Path("build/verification")
dest.mkdir(parents=True, exist_ok=True)


def git(*args):
    return check_output(["git", "-C", repo, *args])


def verify(base, fix, key, lib):
    with TemporaryDirectory() as tmp:
        src = Path(tmp)
        for directory, names in [
            ("ecvm", ["ural_cpu.cpp", "ural_cpu.hpp"]),
            (lib, ["ural.cpp", "ural.hpp", "fixed_coding.hpp"]),
        ]:
            (src / directory).mkdir(parents=True)
            for name in names:
                file = directory + "/" + name
                (src / file).write_bytes(git("show", base + ":" + file))
        test = f"tests/{key}.cpp"
        (src / "tests").mkdir()
        for file in ("tests/fixture.hpp", test):
            (src / file).write_bytes(git("show", fix + ":" + file))
        for expected in [1, 0]:
            if expected == 0:
                patch = git("diff", pins["bases"]["master"], fix, "--", "ecvm")
                run(["git", "apply", "-"], cwd=src, input=patch, check=True)
            run(
                [
                    os.getenv("CXX", "c++"),
                    "-std=c++11",
                    "-include",
                    "cstdint",
                    "-Iecvm",
                    "-I" + lib,
                    test,
                    "ecvm/ural_cpu.cpp",
                    lib + "/ural.cpp",
                    "-o",
                    "probe",
                ],
                cwd=src,
                check=True,
                timeout=60,
            )
            result = run(["./probe"], cwd=src, capture_output=True, timeout=5)
            if result.returncode != expected:
                raise RuntimeError((base, key, expected, result))


rows = []
for key, fix in pins["fixes"].items():
    rev = fix["revision"]
    if git("rev-parse", rev + "^").decode().strip() != pins["bases"]["master"]:
        raise ValueError("unexpected patch parent")
    for branch, base in pins["bases"].items():
        lib = "libural" if branch == "master" else "qtemural/libural"
        verify(base, rev, key, lib)
        print(branch, key, "reproduced before, passed after", flush=True)
        rows.append(dict(base=base, branch=branch, fix=key, **fix, before=1, after=0))
(dest / "upstream.json").write_text(json.dumps(rows, indent=2) + "\n")
