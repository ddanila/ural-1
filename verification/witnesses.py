"""Feed the solver witnesses through the independent executable projections."""

import json
from control import OUT, check, simulate, save


def vectors():
    rtl = json.loads((OUT / "rtl.json").read_text())
    c = json.loads((OUT / "c.json").read_text())
    for group in ("covers", "mutations"):
        for row in rtl[group]:
            w = row["witness"]
            yield "rtl/" + row["name"], w["input"], tuple(w["reference"])
        for row in c[group]:
            w = row["witness"]
            i = w["inputs"]
            key = i["cmd"] & 7
            pins = dict(
                i, key=int(bool(key and i["keys"] & (1 << (key - 1)))), modifier=i["hi"]
            )
            yield (
                "c/" + row["name"],
                [pins[k] for k in rtl["inputs"]],
                tuple(w["expected"][k] for k in rtl["outputs"]),
            )


def verify():
    jobs = list(vectors())
    check(len(jobs) >= 40, "incomplete witness set")
    for model in ("Rattle", "RTL"):
        results = simulate(model, [v for name, v, expected in jobs])
        for (name, v, expected), actual in zip(jobs, results, strict=True):
            check(
                actual == expected,
                f"{name} {model} {v} got {actual} expected {expected}",
            )
    save(
        OUT / "witnesses.json",
        [dict(case=name, inputs=v, expected=expected) for name, v, expected in jobs],
    )
    print(len(jobs), "solver witnesses replayed on Rattle and RTL")


if __name__ == "__main__":
    verify()
