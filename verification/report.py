"""Combine current proof results and empirical measurements without pooling them."""

from collections import Counter
import hashlib
import json
from pathlib import Path
from subprocess import check_output
import sys

sys.path.insert(0, "quorum")
from cases import check
from main import save, revisions

OUT = Path("build/verification")


def load(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_proofs(proof, counts):
    for (group, status), minimum in zip(
        [("proofs", "pass"), ("covers", "reached"), ("mutations", "detected")],
        counts,
        strict=True,
    ):
        rows = proof[group]
        check(
            len({r["name"] for r in rows}) == len(rows) >= minimum, group + " coverage"
        )
        for r in rows:
            check(r["result"] == status, r["name"])
            if group != "proofs":
                check(r["witness"], "missing witness")


def main():
    q = load("build/quorum/report.json")
    models = revisions()
    check(q["models"] == models, "model changed during comparison")
    models["control"] = load("quorum/control-model.json")
    models["built_control_sha256"] = sha(Path("build/rattle/control"))
    models["yosys"] = check_output(["yosys", "-V"], text=True).strip()
    proof = {k: load(OUT / (k + ".json")) for k in ("c", "rtl", "rattle")}
    validate_proofs(proof["c"], [20, 17, 2])
    validate_proofs(proof["rtl"], [2, 11, 10])
    check(proof["c"]["sha256"]["ref.h"] == sha(OUT / "ref.h"), "stale C reference")
    check(
        proof["rattle"]["laws"]
        and proof["rattle"]["contracts"]
        and proof["rattle"]["examples"] > 0,
        "missing Rattle evidence",
    )
    for k, limits in (("product-c", [5, 6, 4]), ("product-rtl", [1, 5, 8])):
        proof[k] = load(OUT / (k + ".json"))
        validate_proofs(proof[k], limits)
    proof["product-rattle"] = load(OUT / "product-rattle.json")
    product = proof["product-rattle"]
    check(
        len(product["laws"]) == 11
        and len(product["contracts"]) == 7
        and product["examples"] == 3,
        "missing Rattle product evidence",
    )
    models["product"] = load("quorum/product-model.json")
    models["built_product_sha256"] = sha(Path("build/rattle/product"))
    timing = load("build/timing/summary.json")
    timing["audit"] = load("build/timing/rounding.json")
    check(
        timing["seeded"]["count"] == 10000 and len(timing["audit"]) == 9,
        "timing coverage",
    )
    check(
        all(
            (Path("build/timing/replay") / (k + ".json")).is_file()
            for k in timing["cases"]
        ),
        "missing timing replay",
    )
    control = load(OUT / "control.json")
    witnesses = load(OUT / "witnesses.json")
    check(
        len(witnesses)
        == sum(len(proof[k][g]) for k in ("c", "rtl") for g in ("covers", "mutations")),
        "missing replay",
    )
    upstream = load(OUT / "upstream.json")
    check(
        len(upstream) == 6
        and all((r["before"], r["after"]) == (1, 0) for r in upstream),
        "patch coverage",
    )
    workloads = load("build/workloads/matrix.json")
    check(len(workloads) == 105, "missing workload")
    summaries = {
        name: dict(Counter(r["status"] for r in rows))
        for name, rows in [("control", control), ("quorum", q["cases"])]
    }
    check(
        all(
            set(v) <= {"accepted", "match", "pass", "unresolved"}
            for v in summaries.values()
        ),
        "unexpected failure",
    )
    split = [r["id"] for r in workloads if r["first_divergence"]]
    dashboard = dict(
        models=models,
        seed=q["seed"],
        proofs=proof,
        evidence=load("evidence/control.json"),
        empirical=dict(
            counts=summaries,
            timing=timing,
            solver_witness_replays=witnesses,
            control=control,
            quorum=[
                {k: r[k] for k in ("id", "models", "status", "first", "replay")}
                for r in q["cases"]
            ],
            workloads=dict(total=len(workloads), splits=split),
        ),
        unresolved=q["open_readings"],
        patches=upstream,
    )
    save(OUT / "report.json", dashboard)
    text = [
        "# Ural-1 verification",
        "",
        "Suite `" + models["suite"] + "` · seed " + str(q["seed"]),
        "",
        "## Formal verification",
        "",
        "See the [checked scope and assumptions](../../evidence/verification.md) and [full witness data](report.json).",
        "",
        "| Target | Proved | Reachable cover goals | Mutations detected |",
        "|---|---:|---:|---:|",
    ]
    for k in ("c", "rtl", "product-c", "product-rtl"):
        text.append(
            "| "
            + k.upper()
            + " | "
            + " | ".join(
                str(len(proof[k][g])) for g in ("proofs", "covers", "mutations")
            )
            + " |"
        )
    text += [
        "",
        "### Rattle product contracts and laws",
        "",
        ", ".join(product["contracts"]),
        "",
        ", ".join(product["laws"]),
        "",
        "### Rattle control contracts and laws",
        "",
        ", ".join(proof["rattle"]["contracts"]),
        "",
    ]
    text.extend(
        f"- {name} · {claim}" for name, claim in proof["rattle"]["laws"].items()
    )
    text += ["", "### Counterexamples to deliberate faults", ""]
    for k in ("c", "rtl", "product-c", "product-rtl"):
        for r in proof[k]["mutations"]:
            text.append(
                f"- {k.upper()} · {r['name']} · `{json.dumps(r['witness'], separators=(',', ':'))}`"
            )
    text += [
        "",
        "## Empirical comparison",
        "",
        f"- {len(witnesses)} solver witnesses replayed through both Rattle and RTL",
        f"- {proof['rattle']['examples']} executable Rattle examples",
    ]
    for name, counts in summaries.items():
        text.append(
            "- "
            + name
            + " · "
            + ", ".join(f"{n} {s}" for s, n in sorted(counts.items()))
        )
    text += [
        "- [Workloads](../workloads/matrix.md) · "
        + str(len(workloads))
        + " jobs · splits in "
        + ", ".join(split),
        "",
        "### Control replays",
        "",
        "| Case | Participants for PC | Result | First difference |",
        "|---|---|---|---|",
    ]
    for row in control:
        key = row["id"]
        text.append(
            f"| [{key}](replay/{key}.json) | {', '.join(row['fields']['pc']['models'])} | {row['status']} | {row['first_divergence'] or '—'} |"
        )
    diffs = timing["seeded"]["differences"]
    text += [
        "",
        "## Arithmetic timing",
        "",
        "[Sources and limits](../../evidence/timing.md) · [Clock](../timing/clock.json) · [Rattle product checks](product-rattle.json)",
        "",
        f"{len(timing['cases'])} directed traces and 10,000 seeded products. Per-shift and single-cut results differ on {diffs['05']} accumulations and {diffs['06']} multiplications. Single-cut and exact results differ on {diffs['once_vs_exact']} inputs.",
        "",
        "The diagnostic build reproduces EMURAL's final printer and drum on all nine paths. The table shows the first differing product in each path.",
        "",
        "| Job | Input | PC | Command | Raw guard (decimal) | Per shift S | Exact S |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in timing["audit"]:
        text.append(
            "| "
            + " | ".join(
                str(row[k])
                for k in (
                    "id",
                    "stage",
                    "pc",
                    "command",
                    "guard",
                    "guarded_s",
                    "exact_s",
                )
            )
            + " |"
        )
    text += [
        "",
        "### Directed timing replays",
        "",
        ", ".join(f"[{k}](../timing/replay/{k}.json)" for k in timing["cases"]),
    ]
    text += ["", "## Unresolved readings and gaps", ""]
    for name, r in q["open_readings"].items():
        text.append(f"- {name} · {r['pages']} · {r['reading']}")
    for r in dashboard["evidence"]:
        text.append(f"- {r['status']} · {r['source']} · {r['claim']}")
    text += [
        "",
        "## Independent fork patches",
        "",
        "[Branch details and proposed PRs](../../evidence/upstream.md)",
        "",
    ]
    for r in upstream:
        text.append(
            f"- {r['branch']} `{r['base'][:12]}` · {r['title']} · `{r['revision'][:12]}` · failed before, passed after"
        )
    (OUT / "report.md").write_text("\n".join(text) + "\n")
    print(OUT / "report.md", summaries)


if __name__ == "__main__":
    main()
