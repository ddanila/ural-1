"""Ural-1 tape transfer timing: an event-list reference model of the rules in evidence/clock.md.

Page citations: B = vol. III (1-based scan), T = vol. II, Y = Yushchenko 1963.

  python clock.py LOG...     check the "transfer" lines of the logs (ural1-run --transfers)
  python clock.py --sweep    table of how the end of an input falls
"""
import os
import random
import re
import sys

TACT = 10_000_000                                    # T14 fig. 7.2, B55, Y198
ZONE0, ZONE_STEP, ZONE_LEN = 338_000, 1_901_000, 1_873_000
C4_LEAD = 18_000
C120 = [28_000, 178_000] + [328_000 + 190_000 * i for i in range(51)]
KINDS = ("punch", "read", "record")                  # punched input, magnetic input, recording
FIELDS = ("sl", "end", "stop", "done", "s", "r")

PUNCH_FULL = ([35, 31, 27, 23, 19, 15, 11, 7, 3],    # B518 fig. 10.6
              [36, 34, 30, 26, 22, 18, 14, 10, 6, 2],
              [33, 29, 25, 21, 17, 13, 9, 5, 1],
              [32, 28, 24, 20, 16, 12, 8, 4])
PUNCH_HALF = ([], [36, 33, 30, 27, 24, 21], [35, 32, 29, 26, 23, 20], [34, 31, 28, 25, 22, 19])

FAULTS = {
    "c4_late": "C4 comes 18 us later, at the zone start",
    "no_300us": "the 300 us delay after SL is missing",
    "gap_ignored": "the leading edge of B1 is 128 pulses earlier by time, not by count",
    "three_b1": "three B1 instead of four",
    "wrong_n": "drum position n is one too high",
    "sl_after_end": "an SL between U5 and the stop is accepted",
    "sl_before_end_ignored": "an extra SL before U5 is ignored",
    "m3_stops_at_end": "M3 stops at U5 instead of the tact boundary",
    "sign_row_wrong": "the sign of a full punched word is in row 1, not row 2",
    "no_idle_tact": "the idle tact after the stop is missing",
    "a2_not_a2_4": "recording ends at a2 instead of two words later",
    "m3_overwrites": "M3 replaces the group in R instead of adding ones to it",
    "shifter_right": "a partly filled shifter is right-aligned",
    "record_at_once": "a recorded word enters R whole, with its last group",
    "group_before_sl": "a drum group on the same C120 pulse as an SL goes to S, not R",
    "count_0_here": "a B1 lead on count 0 is at the zone start, not at count 512 of the zone before",
}


def pulse_time(q):
    """Time of drum pulse q, counted 1, 2, ... from turn 0; only zones hold pulses (B226-227)."""
    zones, pulse = divmod(q - 1, 512)
    turn, zone = divmod(zones, 4)
    return turn * TACT + ZONE0 + ZONE_STEP * zone + (pulse + 1) * ZONE_LEN // 512


def c120_after(t, *, trailing=False):
    """Trailing edge of the first C120 pulse whose leading (or trailing) edge is after t."""
    turn = t // TACT
    edges = (k * TACT + lead for k in (turn - 1, turn, turn + 1) for lead in C120)
    return next(e + 120_000 for e in edges if e + (120_000 if trailing else 0) > t)


def b1_signals(address, first_turn, turns, fault=None):
    """(leading edge, trailing edge, zone) of every B1 for this address (B241-242)."""
    n = (address & 0o1777) >> 1
    if fault == "wrong_n":
        n = (n + 1) % 512
    signals = []
    for zone in range(4 * first_turn, 4 * (first_turn + turns)):
        q = 512 * zone + 512 - n
        lead = pulse_time(q - 128)
        if fault == "gap_ignored":
            lead = pulse_time(q) - 128 * ZONE_LEN // 512
        if fault == "count_0_here" and n == 384:
            lead += ZONE_STEP - ZONE_LEN if zone % 4 else TACT - 3 * ZONE_STEP - ZONE_LEN
        signals.append((lead, pulse_time(q), zone % 4))
    return signals


def drum_access(sl, address, fault=None):
    """The B1 (trailing edge, zone) that serve one word after its SL, and the end of B8 (B242, B370)."""
    due = sl + (0 if fault == "no_300us" else 300_000)
    turn = due // TACT
    taken = [(trail, zone) for lead, trail, zone in b1_signals(address, turn - 1, 5, fault) if lead >= due]
    taken = taken[:3 if fault == "three_b1" else 4]
    c4 = (k * TACT + ZONE0 + ZONE_STEP * z - (0 if fault == "c4_late" else C4_LEAD)
          for k in range(turn, turn + 5) for z in range(4))
    return taken, next(t for t in c4 if t > taken[-1][0])


def play(kind, full, count, last, cell, start, origin, zone, words, fault=None):
    """The whole result of `transfer`, plus what the sweep needs. Inner times count from `start`."""
    if kind not in KINDS or count < 1 or zone < origin or len(words) != 4:
        raise ValueError("bad transfer: kind, count, zone before origin, or number of words")
    if fault is not None and fault not in FAULTS:
        raise ValueError(f"unknown fault {fault}")
    recording, magnetic = kind == "record", kind != "punch"

    def x(c):                                        # start of cell c0+c; the tape starts after tact 1
        return TACT + zone - origin + c * cell

    def sl(j):                                       # B372, B379-380 fig. 13.8
        return x(1 + j) + (30_000 if magnetic else 0)

    # The access that ends the transfer: input word N, recorded word N+2 (B370, B420).
    step = 2 if full else 1                          # half-word addresses to the next word
    final, address = count + 2, last + 2 * step if recording else last
    if recording and fault == "a2_not_a2_4":
        final, address = count, last
    end = drum_access(sl(final), address, fault)[1]
    stop = (end // TACT + 1) * TACT                  # B370-371

    events = []                                      # (time, action, data)
    for j in range(max(1, count - 1), final + 5):    # SLs; none from U5 on (B352, B379)
        limit = stop if fault == "sl_after_end" else end
        if sl(j) < limit and not (fault == "sl_before_end_ignored" and j > final):
            events.append((c120_after(sl(j)), "SL", j))
    for k, word in enumerate(words, count):
        c = 2 + k                                    # the cell of word k
        if recording:                                # B371: zone 0 holds the highest nine bits
            if k > final:                            # only two words beyond a2 are read
                continue
            at = last + step * (k - count)
            groups = drum_access(sl(k), at, fault)[0]
            for trail, z in groups:
                place = z if full else z - 2 * (at & 1)      # a half word goes to the upper half
                if 0 <= place < (4 if full else 2):
                    entry = c120_after(groups[-1][0] if fault == "record_at_once" else trail)
                    events.append((entry, "GROUP", word & 0o777 << 27 - 9 * place))
        elif kind == "punch":                        # B264-269, B379
            for i, bits in enumerate(PUNCH_FULL if full else PUNCH_HALF):
                if fault == "sign_row_wrong" and full:
                    bits = [b for b in bits if b != 36] + ([36] if i == 0 else [])
                entry = c120_after(x(c) + cell // 8 + i * cell // 4 + 200_000, trailing=True) + 170_000
                if entry < end and entry < sl(k + 2):
                    events.append((entry, "ROW", (sum(word & 1 << b - 1 for b in bits), (k, i))))
        else:                                        # B285-291: twelve octal digits, high first
            for i in range(12):
                row = x(c) + i * cell // 12
                if row + 180_000 < end:
                    events.append((row + 180_000, "DIGIT", (word >> 33 - 3 * i & 7, (k, i))))
                m3 = row + 500_000
                if i % 3 == 2 and m3 < (end if fault == "m3_stops_at_end" else stop):
                    events.append((c120_after(m3), "M3", i // 3))

    s = r = 0
    rows, shifter = [], []                           # rows now in R; (digit, row) now in the shifter
    # On the same C120 pulse S takes R as it was before the pulse, so the SL is played first.
    late = fault == "group_before_sl"
    for _, action, data in sorted(events, key=lambda e: (e[0], (e[1] == "SL") == late)):
        if action == "SL":
            s, r, rows = r, 0, []
        elif action == "GROUP":
            r |= data
        elif action == "ROW":
            r |= data[0]
            rows.append(data[1])
        elif action == "DIGIT":
            shifter.append(data)
        elif action == "M3":
            digits = [d for d, _ in shifter]
            blank = [0] * (3 - len(digits))          # missing rows are zeros (B486 p.127)
            a, b, c = blank + digits if fault == "shifter_right" else digits + blank
            place = 27 - 9 * data
            if fault == "m3_overwrites":
                r &= ~(0o777 << place)
            r |= (a << 6 | b << 3 | c) << place
            rows += [row for _, row in shifter]
            shifter = []
    done = stop + (0 if fault == "no_idle_tact" else TACT)
    return {"sl": start + sl(final), "end": start + end, "stop": start + stop, "done": start + done,
            "s": s, "r": r, "rows": rows, "extra_sl": sl(final + 1) < end}


def transfer(kind, full, count, last, cell, start, origin, zone, words, fault=None):
    """Predicted sl, end, stop, done (elapsed ns), s and r (ints); `words` are words N..N+3."""
    result = play(kind, full, count, last, cell, start, origin, zone, words, fault)
    return {f: result[f] for f in FIELDS}


def random_case(rng, kind=None, full=None, cell=None):
    kind = kind or rng.choice(KINDS)
    full = rng.randrange(2) if full is None else full
    words = [rng.randrange(1 << 36) & (0o777777777777 if full else 0o777777000000) for _ in range(4)]
    if kind != "record" and rng.random() < 0.2:      # word N is the last of its zone: blanks follow
        words[1:] = [0, 0, 0]
    cell = cell or rng.choice((11_818_181, 13_000_000, 14_444_444, rng.randint(11_818_181, 14_444_444)))
    origin = rng.randrange(10**10)
    return [kind, full, rng.randint(1, 1023), rng.randrange(0, 2048, 1 + full), cell,
            rng.randrange(10**5) * TACT, origin, origin + rng.randrange(10**10), words]


def cases(seed, count):
    """Yield `count` random argument tuples for `transfer`; half of them aim at a rare moment."""
    rng = random.Random(seed)
    for number in range(count):
        aim = number % 8
        if aim == 1:                                 # U5 between punched rows 1 and 2, sign set
            while True:
                case = random_case(rng, "punch", 1, rng.randint(11_818_181, 12_200_000))
                case[8] = [word | 1 << 35 for word in case[8]]
                if len(play(*case)["rows"]) == 1:
                    break
        elif aim == 5:                               # an SL and a drum group near each other
            while True:
                case = random_case(rng, "record", cell=rng.randint(11_818_181, 12_200_000))
                case[8] = [word | 0o111111111111 & -(1 << (0 if case[1] else 18)) for word in case[8]]
                if transfer(*case) != transfer(*case, "group_before_sl"):
                    break
        else:
            case = random_case(rng)
        if aim in (3, 7):                            # D less than a pulse before a B1 lead, or on it;
            if aim == 7:                             # or just after a lead on count 0 (n = 384)
                case[3] = case[3] & 0o2001 | 0o1400
            kind, full, _, last, _, start, *_ = case
            address = last + 2 * (1 + full) if kind == "record" else last
            due = play(*case)["sl"] - start + 300_000
            lead = rng.choice([b1[0] for b1 in b1_signals(address, due // TACT + 1, 1)])
            case[7] += lead - due + (rng.randint(1, 28_000) if aim == 7 else -rng.randint(0, 3_600))
        yield tuple(case)


def show(field, value):
    return f"{value:012o}" if field in "sr" else str(value)


def log_line(kind, full, count, last, cell, start, origin, zone, words, loop=10**12, fault=None):
    """A log line made by this model (for tests)."""
    result = transfer(kind, full, count, last, cell, start, origin, zone, words, fault)
    head = (f"transfer kind={kind} full={full} count={count} last={last:04o} cell={cell} "
            f"start={start} origin={origin} zone={zone} loop={loop}")
    out = {f: show(f, result[f]) for f in FIELDS}
    return (f"{head} sl={out['sl']} end={out['end']} stop={out['stop']} done={out['done']} "
            f"words={','.join(f'{w:012o}' for w in words)} s={out['s']} r={out['r']}")


def check(path_or_lines, fault=None):
    """(differences, number of transfer lines) for a log file or an iterable of lines."""
    lines = path_or_lines
    if isinstance(lines, (str, os.PathLike)):
        with open(lines, encoding="utf-8") as f:
            lines = f.read().splitlines()
    differences, checked = [], 0
    for number, line in enumerate(lines, 1):
        if not line.startswith("transfer "):
            continue
        checked += 1
        try:
            v = dict(re.findall(r"(\w+)=(\S*)", line))
            num = {k: int(v[k]) for k in ("full", "count", "cell", "start", "origin", "zone", "loop")}
            words = [int(w, 8) for w in v["words"].split(",")]
            logged = {f: int(v[f], 8 if f in "sr" else 10) for f in FIELDS}
            want = transfer(v["kind"], num["full"], num["count"], int(v["last"], 8), num["cell"],
                            num["start"], num["origin"], num["zone"], words, fault)
        except (KeyError, ValueError) as error:
            differences.append(f"line {number}: unusable: {error!r}")
            continue
        if num["zone"] - num["origin"] >= num["loop"]:   # the first match is within one loop
            differences.append(f"line {number}: zone is a whole loop or more after origin")
        differences += [f"line {number}: {f} logged {show(f, logged[f])}, expected {show(f, want[f])}"
                        for f in FIELDS if logged[f] != want[f]]
    return differences, checked


def sweep(phases=100, positions=64):
    """How the end falls, over the phase of the zone against the drum and over n."""
    print(f"{phases} phases x {positions} positions n, full words, N = 1")
    print(f"{'kind':7}{'cell, ns':>11}{'S not nominal':>15}   rows in R of the word after S: share of cases")
    ones = [0o777777777777] * 4
    for kind in KINDS:
        for cell in (11_818_181, 13_000_000, 14_444_444):
            extra, seen, total = 0, {}, phases * positions
            for p in range(phases):
                for n in range(0, 512, 512 // positions):
                    out = play(kind, 1, 1, 2 * n, cell, 0, 0, p * TACT // phases + 37, ones)
                    extra += out["extra_sl"]
                    seen[len(out["rows"])] = seen.get(len(out["rows"]), 0) + 1
            table = "  ".join(f"{k}:{100 * seen[k] / total:.1f}%" for k in sorted(seen))
            print(f"{kind:7}{cell:11}{100 * extra / total:14.1f}%   {'-' if kind == 'record' else table}")


def main(args):
    if args == ["--sweep"]:
        sweep()
        return 0
    if not args:
        print(__doc__)
        return 1
    bad = checked = 0
    for path in args:
        differences, lines = check(path)
        for text in differences:
            print(f"{path}: {text}")
        bad, checked = bad + len(differences), checked + lines
    print(f"{checked} transfers checked, {bad} differences")
    return 1 if bad or not checked else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
