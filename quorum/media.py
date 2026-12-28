"""Generate annotated punched fixtures. Only the example programs are assembled."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ural


def zone(number, values, decimal=False):
    data = [f"8{v:010d}" if decimal else f"80{v:06o}000" for v in values]
    return (
        "\n".join(
            [
                f"# Zone {number:o}",
                "82000200000",
                "80000000000",
                f"8{number:05o}00000",
                "80000000000",
                "80000000000",
                *data,
            ]
        )
        + "\n"
    )


def punched(program):
    # Z18–20. Twenty blank intervals separate the bootstrap from zone 3.
    boot = [0o310011, 0o010003, 0o001723, 0, 0o315724, 0o010004, 0o007402]
    return (
        zone(2, boot + [0] * 20)
        + zone(3, program + [0] * (0o1724 - 0o11 - len(program)))
        + zone(4, [4937689432] + [0] * ((0o7402 - 0o5724) // 2), True)
    )


def demo():
    # Editorial zone 3. T50's division followed by print, feed and halt.
    return punched(
        [
            0o024020,
            0o074022,
            0o320000,
            0o340000,
            0o374024,
            0,
            0,
            0o133000,
            0,
            0o160000,
            0,
            0o320000,
            0,
        ]
    )


def recorder(tape):
    # Repack the book zones as data behind a new 31/03 recording program.
    code = []
    data = []
    for part in tape.split("zone ")[1:]:
        number, *words = part.split()
        start = 0o200 + len(data)
        for word in words:
            assert len(word) == 12
            data.extend([int(word[:6], 8), int(word[6:], 8)])
        code.extend(
            [0o314000 + start, 0o030000 + int(number, 8), 0o4200 + len(data) - 2]
        )
    code.append(0o370000)
    assert len(code) <= 0o200 - 0o20 and len(data) <= 0o3600
    return zone(
        2, [0o310020, 0o010003, 0o200 + len(data) - 1, 0o220020] + [0] * 23
    ) + zone(3, code + [0] * (0o200 - 0o20 - len(code)) + data)


def library(file):
    return (Path("library/media") / file).read_text()


def example(name):
    return ural.tape(*ural.assemble(Path(f"examples/{name}.asm").read_text())[:2])


def fixtures():
    def case(name, source, deck, **options):
        return dict(id=name, source=source, deck=deck, **options)

    yield case("zhdanyuk", "Z19", punched([0o370000]), pc="0012")
    yield case("visitor", "Z19", demo(), pc="0016", printer=["320000000000", ""])
    # The guides stop after loading. Run then takes them to the end.
    for name, source, pc, total in [
        ("add", "M122", "0026", 1 + 2),
        ("loop", "M132", "0032", sum(range(1, 6))),
    ]:
        yield case(
            "guide-" + name,
            source,
            example("guides/" + name),
            resume=["0020"],
            pc=pc,
            printer=[f"{total:012o}"],
        )
    image = "entry 0100\n0100 314200\n0101 030011\n0102 004204\n0103 370000\n0200 000007\n0202 000010\n0204 000011\n"
    old = "zone 0011\n111111111111\n"
    new = "zone 0011\n000007000000\n000010000000\n000011000000\n"
    for name, options in [
        ("replace", {"write": True, "output": new}),
        ("protected", {"stop": "protected", "output": old}),
        ("interrupted", {"write": True, "limit": 4, "stop": "limit", "output": old}),
    ]:
        yield case(name, "M142", image, tape=old, **options)
    operands = "zone 0011\n133000000000\n160000000000\n"
    yield case(
        "roundtrip",
        "M142",
        magnetic_job(True),
        write=True,
        output=operands,
        pc="0033",
        printer=["320000000000", ""],
    )
    yield case(
        "playback",
        "M142",
        magnetic_job(False),
        tape=operands,
        pc="0030",
        printer=["320000000000", ""],
    )
    yield case("missing-zone", "M142", magnetic_job(False), stop="media-error")
    for variant in ["runnable", "printed"]:
        tape = library(variant + ".umt")
        yield case("record-" + variant, "M142", recorder(tape), write=True, output=tape)
        fixed = variant == "runnable"
        yield case(
            "load-" + variant,
            "M262",
            library("loader.upt"),
            tape=tape,
            resume=["0005", "3720"] if fixed else ["0005"],
            pc="3732" if fixed else "3723",
        )
    yield case(
        "magnetic-demo",
        "M262",
        library("demo.upt"),
        tape=library("runnable.umt"),
        resume=["0005"],
        pc="0123",
        printer=["160342031701", "101103000614"],
    )


def magnetic_job(record):
    # Small original desk exercise. Record the two full operands, load
    # them elsewhere, then print the quotient.
    job = [
        0o314040,
        0o030011,
        0o004042,
        0o314050,
        0o020011,
        0o004052,
        0o024050,
        0o074052,
        0o320000,
        0o340000,
        0o370000,
    ]
    if record:
        return zone(2, [0o310020, 0o010003, 0o43, 0o220020] + [0] * 23) + zone(
            3, job + [0] * (0o20 - len(job)) + [0o133000, 0, 0o160000, 0]
        )
    return zone(2, [0o310020, 0o010003, 0o27, 0o220020] + [0] * 23) + zone(3, job[3:])


if __name__ == "__main__":
    root = Path("build/media")
    root.mkdir(exist_ok=True, parents=True)
    (root / "visitor.upt").write_text(demo())
    (root / "roundtrip.upt").write_text(magnetic_job(True))
    (root / "playback.upt").write_text(magnetic_job(False))
    (root / "film.upt").write_text(example("film/division-test"))
    for name in ("add", "loop"):
        (root / f"guide-{name}.upt").write_text(example("guides/" + name))
