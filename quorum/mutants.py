"""Change one line of the C or RTL source and require a fixture to notice.

The fragments below quote both models. Do not open this file in a session
that writes a model. Changes that cannot alter a result (phi after 04 and 06)
are omitted, as is 23 with a key on, which the EMURAL runner cannot set.
"""

import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import devices
import media
import runners
from cases import arithmetic_cases, check, controls

OUT = Path("build/mutants")
CORE = runners.DAC / "machines/ural1/ural1.c"
RTL = Path("rtl/ural.sv")
C = [
    (
        'add: drop end-around carry',
        'return (sum & ACC) + (sum >> 43);',
        'return (sum & ACC);',
    ),
    (
        '04: keep operand sign',
        'x |= SIGN;\n        } else if',
        'x |= 0;\n        } else if',
    ),
    (
        '26 sets phi',
        '(op == 001 || op == 003) && excess',
        '(op == 001 || op == 003 || op == 026) && excess',
    ),
    (
        '03 never sets phi',
        '(op == 001 || op == 003) && excess',
        '(op == 001) && excess',
    ),
    (
        '05 never sets phi',
        'm->phi = accumulate && excess(seen >> 6);',
        'm->phi = false;',
    ),
    (
        'mul rounding 040->037',
        'magnitude + 040)',
        'magnitude + 037)',
    ),
    (
        'mul: no guard bits',
        'part >>= 1;',
        'part = (part >> 1) & ~UINT64_C(1);',
    ),
    (
        'div: phi unset on equality',
        'm->phi |= m->equal_magnitudes;',
        '',
    ),
    (
        'div: no equality toggle',
        'if (m->equal_magnitudes && !divisor_sign)',
        'if (0)',
    ),
    (
        'div: phi ignored for overflow',
        'm->phi = negative == (bool)(m->s >> 36);',
        'm->phi = false;',
    ),
    (
        'norm: count off on right shift',
        'm->exponent = BIT(18);\n',
        'm->exponent = BIT(19);\n',
    ),
    (
        'norm: omega not set for zero',
        'm->omega = true;\n            m->exponent',
        'm->exponent',
    ),
    (
        '10 ignores operand sign',
        '(x & SIGN));\n        break;\n    case 011',
        '(0));\n        break;\n    case 011',
    ),
    (
        '11 always shifts left',
        'if (m->s >> 36)\n            shift_right',
        'if (0)\n            shift_right',
    ),
    (
        '11 count mask 077->037',
        '(direct(m->s) >> 18) & 077;',
        '(direct(m->s) >> 18) & 037;',
    ),
    (
        '11 omega wrong',
        'm->omega = !(m->r & MAG);\n        break;\n    }\n    case 012',
        'm->omega = m->r == 0;\n        break;\n    }\n    case 012',
    ),
    (
        '12-14 odd short not aligned low',
        'if (addr & 1)\n            x >>= 18;',
        '',
    ),
    (
        '14 omega inverted',
        'op == 014 ? m->r != 0',
        'op == 014 ? m->r == 0',
    ),
    (
        '12 omega uses magnitude',
        ': m->r == 0;\n        break;',
        ': (m->r & MAG) == 0;\n        break;',
    ),
    (
        '16 omega not set',
        'm->omega = m->s >> 36;\n        break;\n    case 017',
        'break;\n    case 017',
    ),
    (
        '17 omega uses full word',
        'm->omega = !(x & MAG);',
        'm->omega = !x;',
    ),
    (
        '20 ignores sign flag',
        '(m->command & 04000 ? SIGN : 0));',
        '0);',
    ),
    (
        '24 step sizes swapped',
        'm->f & 04000 ? 1 : 2',
        'm->f & 04000 ? 2 : 1',
    ),
    (
        '24 ends one late',
        '(m->f & 03777) == 03777',
        '(m->f & 03777) == 0',
    ),
    (
        '25 F width',
        '~m->command & 07777',
        '~m->command & 03777',
    ),
    (
        '30 no negative modifier',
        'base ^= 0377777;',
        'base ^= 0;',
    ),
    (
        'fetch: no end-around carry',
        '(cmd & 0777777) + (cmd >> 18);',
        '(cmd & 0777777);',
    ),
    (
        'fetch: index applied w/o 25',
        '(cmd & 0400000) && m->indexing',
        '(cmd & 0400000)',
    ),
    (
        'phi: default does not skip',
        'm->phi && m->response != URAL1_BLOCK)',
        'm->phi && m->response == URAL1_STOP)',
    ),
    (
        'phi: skip ignored on stop',
        'm->phi && m->response != URAL1_BLOCK)',
        'm->phi && m->response == URAL1_SKIP)',
    ),
    (
        'repeated fetch: limit one short',
        'd >= 0 && d <= 27',
        'd >= 0 && d <= 26',
    ),
    (
        'repeated fetch: limit one long',
        'd >= 0 && d <= 27',
        'd >= 0 && d <= 28',
    ),
    (
        'repeated fetch: next group of rows',
        'd <= -491',
        'd <= -490',
    ),
    (
        'loop counter not cleared',
        'm->f = 0;\n        m->indexing = false;',
        'm->indexing = false;',
    ),
    (
        'pc wraps to 0001',
        'm->pc = pc & 03777;',
        'm->pc = pc > 03777 ? 1 : pc;',
    ),
    (
        'skip does not wrap',
        'm->pc = (m->pc + 1) & 03777;',
        'm->pc = m->pc + 1;',
    ),
    (
        'odd short store high half lost',
        'm->drum[addr] = value >> 18;',
        'm->drum[addr] = (addr & 1) ? value & 0777777 : value >> 18;',
    ),
    (
        '37 does not load',
        'transfer(m, x);\n        if (op == 037)',
        'if (op == 002) transfer(m, x);\n        if (op == 037)',
    ),
    (
        'group: wrong protected check',
        'record && (!media->writable',
        'record && (0',
    ),
    (
        'group: decimal sign lost',
        '(row & BIT(38) ? SIGN : 0)',
        '0',
    ),
    (
        'group: commit partial',
        'if (m->progress < m->length)\n        return false;\n    uint64_t',
        'if (m->progress < m->length && !record)\n        return false;\n    uint64_t',
    ),
    (
        '21 always jumps',
        'if (op == 022 || m->omega)',
        'if (1)',
    ),
    (
        'output sign from the sign digit',
        'digits_of(m) | (m->s & SIGN)',
        'digits_of(m) | (m->s >> 36 ? SIGN : 0)',
    ),
    (
        'digits follow the sign of S',
        '(m->sign ? ~m->s : m->s) & MAG',
        '(m->s >> 36 ? ~m->s : m->s) & MAG',
    ),
    (
        '17 leaves the trigger',
        'm->sign = x & SIGN;\n        m->omega = !(x & MAG);',
        'm->omega = !(x & MAG);',
    ),
    (
        '07 reads its sign after the correction',
        'm->omega = m->sign = negative;',
        '',
    ),
    (
        '15 compares with the sign of S',
        '(m->s >> 34 & 1) == m->sign',
        '(m->s >> 34 & 1) == m->s >> 36',
    ),
    (
        'odd full store takes the high half',
        'if ((addr & 1) && (m->command & 04000))',
        'if (0)',
    ),
    (
        '11 drops the shifted digits',
        'm->r_extra = chain & 077;',
        'm->r_extra = 0;',
    ),
    (
        '05 ignores the extra places of R',
        'factor |= (m->r_sign ? BIT(41) : 0) | m->r_extra;',
        'factor |= m->r_sign ? BIT(41) : 0;',
    ),
    (
        '05 ignores the sign register',
        'factor |= (m->r_sign ? BIT(41) : 0) | m->r_extra;',
        'factor |= m->r_extra;',
    ),
    (
        'phi of 05 waits for the rounding carry',
        'excess(seen >> 6)',
        'excess(m->s)',
    ),
    (
        'the sign of 05 waits for the rounding carry',
        'm->omega = m->sign = seen >> 42;',
        'm->omega = m->sign = rounded >> 42;',
    ),
    (
        '15 drops the shifted digit',
        'm->r_extra = (digits & 1) << 5;',
        'm->r_extra = 0;',
    ),
]
CIRCUIT = [
    ("adder drops the end carry", "sum[42:0] + {42'b0,sum[43]}", "sum[42:0]"),
    ("03 adds", "operand[35] ^ (op==SUB)", "operand[35]"),
    ("04 keeps S sign", "encode(0,magnitude)", "acc"),
    ("26 sets phi", "(op==ADD || op==SUB) &&", "(op!=DIFF && op!=LOAD) &&"),
    ("rounding bit", "s + {36'b0, extra[5]}", "s + {36'b0, extra[4]}"),
    ("05 clears S", "if (op==MUL) acc <= 0;", "acc <= 0;"),
    ("division guard digit", "+ {35'b0,guard_digit}", ""),
    ("06 keeps the product sign", "r <= {seen[1],35'b0};", "r <= {accumulate ? seen[1] : r[35],35'b0};"),
    ("15 stops on a zero R", "s[34] != r[35] ||", "s[34] != r[35] || !(|r[34:0]) ||"),
    ("normalization count", "r <= {r[35],1'b1,magnitude[34:1]};", "r <= 0;"),
    (
        '05 ignores the extra places of R',
        "r_low <= op==MAC ? r_low : 6'd0;",
        'r_low <= 0;',
    ),
    (
        '07 tests the extra places',
        'equal <= &first[42:6];',
        'equal <= &first;',
    ),
    (
        '10 keeps the sign of S',
        '{operand[35], s[34:0] ^ {35{s[36]}}}',
        '{s[36], s[34:0] ^ {35{s[36]}}}',
    ),
    (
        '12 keeps the sign of S',
        'word = {r[35],magnitude} & operand;',
        'word = {r[35],magnitude & operand[34:0]};',
    ),
    (
        '05 ignores the sign register',
        "{r_sign,40'b0}",
        "41'b0",
    ),
    (
        'phi of 05 waits for the rounding carry',
        '(seen[1] ^ seen[0])',
        '(rounded[36] ^ rounded[35])',
    ),
    (
        '17 keeps the sign register',
        'r_sign <= op==MAC && r_sign;',
        'r_sign <= r_sign;',
    ),
    (
        '20 loses its sign',
        'word = {operand[11],6',
        "word = {1'b0,6",
    ),
]


def build(job):
    kind, name, old, new = job
    folder = OUT / (kind + "-" + "".join(c if c.isalnum() else "-" for c in name))
    folder.mkdir(parents=True, exist_ok=True)
    original = CORE if kind == "C" else RTL
    text = original.read_text()
    if old:
        check(text.count(old) == 1, f"{name}: update the quoted fragment")
        text = text.replace(old, new)
    source = folder / original.name
    source.write_text(text)
    if kind == "C":
        args = ["cc", "-w", "-std=c11", "-O1", "-o", folder / "run"]
        for path in ("machines/ural1", "common/media", "common/trace"):
            args += ["-I", runners.DAC / path]
        args += [runners.DAC / "runners/native/ural1_run.c", source]
        command = [folder / "run"]
    else:
        args = ["iverilog", "-g2012", "-s", "bench", "-o", folder / "run"]
        args += [source, "rtl/bench.sv"]
        command = ["vvp", folder / "run"]
    subprocess.run(args, check=True)
    return command


def observe(job):
    kind = job[0]
    runners.COMMANDS[kind] = build(job)
    seen = {}
    programs = list(arithmetic_cases(8))
    if kind == "C":
        programs += controls()
    for case in programs:
        try:
            seen[case["id"]] = runners.run(kind, case)
        except (ValueError, subprocess.SubprocessError) as err:
            seen[case["id"]] = type(err).__name__
    for case in media.fixtures() if kind == "C" else ():
        try:
            seen[case["id"]] = devices.observe(kind, case)[0]
        except (ValueError, subprocess.SubprocessError) as err:
            seen[case["id"]] = type(err).__name__
    return seen


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    jobs = [("C", "baseline", "", ""), ("RTL", "baseline", "", "")]
    jobs += [("C", *row) for row in C] + [("RTL", *row) for row in CIRCUIT]
    with ProcessPoolExecutor(min(8, os.cpu_count() or 1)) as pool:
        results = list(pool.map(observe, jobs))
    baseline = {"C": results[0], "RTL": results[1]}
    for seen in results[:2]:
        check(not any(isinstance(v, str) for v in seen.values()), "baseline failure")
    escaped = []
    for job, seen in zip(jobs[2:], results[2:], strict=True):
        hits = [k for k, v in seen.items() if v != baseline[job[0]][k]]
        print(f"{job[0]} {job[1]}: {len(hits)} fixtures, first {next(iter(hits), None)}")
        if not hits:
            escaped.append(job[1])
    check(not escaped, f"unnoticed changes {escaped}")
    print(f"All {len(jobs) - 2} source changes noticed")


if __name__ == "__main__":
    main()
