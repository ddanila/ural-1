"""Ural-1 tape transfer timing: an event-list reference model of the rules in evidence/clock.md.

Page citations: B = vol. III (1-based scan), T = vol. II, Y = Yushchenko 1963.

  python clock.py LOG...     check the "transfer" lines of the logs (ural1-run --transfers)
  python clock.py --one-run LOG...   the same; each log is one run, so time may not go back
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

# Cells of a tape zone: empty, zone number, empty, (data), empty (B261 p.72, B357 p.248, B500 p.107).
# Position 0 is the start of the loop. In a log `zone` is the start of the first cell of the number.
LAYOUT = {"punch": (8, 3, 2, 7), "magnetic": (15, 5, 7, 15)}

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
    "no_lag": "the tape moves at once",
    "lag_from_start": "LAG counts from the start of the first tact, not from its end",
    "lag_in_travel": "the new position counts LAG as travel",
    "no_coast": "the tape stops at once",
    "coast_in_ns": "COAST is added to the position as ns, not as cells",
    "coast_in_time": "the machine waits for the coast",
    "odd_half_low": "a full recording with odd ends leaves the odd half in the low half of the tape word",
    "one_cell_number": "a zone number takes one cell",
    "equal_blanks": "two empty cells follow the zone number on both tapes",
    "equal_gaps": "the gap between zones is 30 cells on both tapes",
}


def layout(kind, fault=None):
    """Cells before the zone number, of the number, between it and the data, and after the data."""
    before, number, blank, after = LAYOUT["punch" if kind == "punch" else "magnetic"]
    if fault == "one_cell_number":
        number = 1
    if fault == "equal_blanks":
        blank = LAYOUT["punch"][2]
    if fault == "equal_gaps":
        before, after = LAYOUT["magnetic"][0], LAYOUT["magnetic"][3]
    return before, number, blank, after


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


def play(kind, full, count, last, cell, start, origin, zone, words, lag, coast, fault=None):
    """The whole result of `transfer`, plus what the sweep needs. Inner times count from `start`."""
    if kind not in KINDS or count < 1 or zone < origin or len(words) != 4:
        raise ValueError("bad transfer: kind, count, zone before origin, or number of words")
    if not (0 <= lag <= 10**9 and 0 <= coast <= 15):
        raise ValueError("lag or coast out of range")
    if fault is not None and fault not in FAULTS:
        raise ValueError(f"unknown fault {fault}")
    recording, magnetic = kind == "record", kind != "punch"
    # Half words, and full words at odd addresses, of which only the odd half is read (B244 p.42, B555
    # fig. 9.18, Y224 p.221), stand in the upper half of R. An input always collects the whole tape word.
    upper = recording and (not full or last & 1)

    # The tape stands still for LAG after tact 1 (B272 p.92, B274 fig. 10.12, B507 p.97, B510 p.93).
    moving = {"no_lag": TACT, "lag_from_start": lag}.get(fault, TACT + lag)

    to_word_1 = sum(layout(kind, fault)[1:3])           # cells from the start of the zone number to word 1

    def x(k):                                        # start of the cell of word k
        return moving + zone - origin + (to_word_1 + k - 1) * cell

    def sl(j):                                       # the third ends word 1 (B372, B379-380 fig. 13.8)
        return x(j - 1) + (30_000 if magnetic else 0)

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
        if recording:                                # B371: zone 0 holds the highest nine bits
            if k > final:                            # only two words beyond a2 are read
                continue
            at = last + step * (k - count)
            groups = drum_access(sl(k), at, fault)[0]
            for trail, z in groups:
                place = z - 2 * (at & 1) if upper else z
                if 0 <= place < (2 if upper else 4):
                    entry = c120_after(groups[-1][0] if fault == "record_at_once" else trail)
                    group = word & 0o777 << 27 - 9 * place
                    events.append((entry, "GROUP", group >> 18 if fault == "odd_half_low" and full and upper
                                   else group))
        elif kind == "punch":                        # B264-269, B379
            for i, bits in enumerate(PUNCH_FULL if full else PUNCH_HALF):
                if fault == "sign_row_wrong" and full:
                    bits = [b for b in bits if b != 36] + ([36] if i == 0 else [])
                entry = c120_after(x(k) + cell // 8 + i * cell // 4 + 200_000, trailing=True) + 170_000
                if entry < end and entry < sl(k + 2):
                    events.append((entry, "ROW", (sum(word & 1 << b - 1 for b in bits), (k, i))))
        else:                                        # B285-291: twelve octal digits, high first
            for i in range(12):
                row = x(k) + i * cell // 12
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
    done = stop + (0 if fault == "no_idle_tact" else TACT) + (coast * cell if fault == "coast_in_time" else 0)
    return {"sl": start + sl(final), "end": start + end, "stop": start + stop, "done": start + done,
            "s": s, "r": r, "rows": rows, "extra_sl": sl(final + 1) < end}


def transfer(kind, full, count, last, cell, start, origin, zone, words, lag, coast, fault=None):
    """Predicted sl, end, stop, done (elapsed ns), s and r (ints).

    `words` are words N..N+3, each as it stands complete in R: for a full recording with odd ends the
    odd half above and zeros below. `count` is then (a2 - a1) / 2 + 1, as for even ends.
    `lag` (ns) and `coast` (cells) are the settings of this tape.
    """
    result = play(kind, full, count, last, cell, start, origin, zone, words, lag, coast, fault)
    return {f: result[f] for f in FIELDS}


def new_position(origin, start, stop, cell, lag, coast, loop, fault=None):
    """Where the tape rests after a transfer: the travel up to the stop, then the coast."""
    if fault == "lag_from_start":
        lag -= TACT
    travel = stop - start - TACT - (0 if fault in ("no_lag", "lag_in_travel") else lag)
    extra = {"no_coast": 0, "coast_in_ns": coast}.get(fault, coast * cell)
    return (origin + travel + extra) % loop


def random_case(rng, kind=None, full=None, cell=None):
    kind = kind or rng.choice(KINDS)
    full = rng.randrange(2) if full is None else full
    last = rng.randrange(2048)
    if full:                                         # one full transfer in three has odd ends
        last = last & ~1 | (rng.randrange(3) == 0)
    whole = full and not (kind == "record" and last & 1)
    words = [rng.randrange(1 << 36) & (0o777777777777 if whole else 0o777777000000) for _ in range(4)]
    if kind != "record" and rng.random() < 0.2:      # word N is the last of its zone: blanks follow
        words[1:] = [0, 0, 0]
    cell = cell or rng.choice((11_818_181, 13_000_000, 14_444_444, rng.randint(11_818_181, 14_444_444)))
    search = rng.randrange(10**10)                   # zone numbers stand at whole cells from position 0
    zone = (search // cell + rng.randint(16, 700)) * cell
    lag = rng.choice((0, 25_000_000, 50_000_000, 10**9, rng.randrange(10**9)))
    return [kind, full, rng.randint(1, 1023), last, cell,
            rng.randrange(10**5) * TACT, zone - search, zone, words, lag, rng.choice((0, 2, rng.randint(0, 15)))]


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
                whole = case[1] and not case[3] & 1
                case[8] = [word | (0o111111111111 if whole else 0o111111000000) for word in case[8]]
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
            case[6] -= lead - due + (rng.randint(1, 28_000) if aim == 7 else -rng.randint(0, 3_600))
        yield tuple(case)


def run_lines(seed, count):
    """The log of one random run: transfers on both tapes, each from where its tape came to rest."""
    rng = random.Random(seed)
    cell = rng.randint(11_818_181, 14_444_444)
    tapes = []                                       # [position, loop, zone numbers, lag, coast]
    for kind in ("punch", "read"):
        at, numbers = 0, []
        for _ in range(rng.randint(1, 5)):
            numbers.append((at + layout(kind)[0]) * cell)
            at += sum(layout(kind)) + rng.randint(1, 60)
        _, *settings = random_case(rng)[8:]
        tapes.append([0, at * cell, numbers, *settings])
    start = 0
    for _ in range(count):
        case = random_case(rng, cell=cell)
        tape = tapes[case[0] != "punch"]
        origin, loop, numbers, lag, coast = tape
        zone = rng.choice(numbers)
        if zone < origin:                            # partly or wholly passed: once round the loop
            zone += loop
        start += rng.choice((0, 0, 1, 50)) * TACT
        case[2], case[5:8], case[9:] = rng.randint(1, 60), (start, origin, zone), (lag, coast)
        yield log_line(*case, loop=loop)
        out = transfer(*case)
        tape[0] = new_position(origin, start, out["stop"], cell, lag, coast, loop)
        start = out["done"]


def show(field, value):
    return f"{value:012o}" if field in "sr" else str(value)


def log_line(kind, full, count, last, cell, start, origin, zone, words, lag, coast, loop=None, fault=None):
    """A log line made by this model (for tests). The default loop ends with the zone, words N long."""
    result = transfer(kind, full, count, last, cell, start, origin, zone, words, lag, coast, fault)
    loop = loop or (zone // cell + count + sum(layout(kind)[1:])) * cell
    out = " ".join(f"{f}={show(f, result[f])}" for f in FIELDS[:4])
    return (f"transfer kind={kind} full={full} count={count} last={last:04o} cell={cell} lag={lag} "
            f"coast={coast} start={start} origin={origin} zone={zone} loop={loop} {out} "
            f"words={','.join(f'{w:012o}' for w in words)} s={result['s']:012o} r={result['r']:012o}")


def parse(line):
    """The fields of a log line; ValueError or KeyError if one is bad or missing."""
    text = dict(re.findall(r"(\w+)=(\S*)", line))
    v = {f: int(text[f]) for f in ("full", "count", "cell", "lag", "coast", "start", "origin", "zone", "loop")}
    v |= {f: int(text[f], 8 if f in "sr" else 10) for f in FIELDS}
    v |= {"kind": text["kind"], "last": int(text["last"], 8),
          "words": [int(w, 8) for w in text["words"].split(",")]}
    if v["loop"] <= 0 or v["cell"] <= 0:
        raise ValueError("loop or cell is not positive")
    return v


def check(path_or_lines, fault=None, one_run=False):
    """(differences, number of transfer lines) for a log file or an iterable of lines.

    Lines of one run must be in order: a tape starts where its last transfer left it. A new run is
    taken to begin when time goes back, or when the cell time or the lag or coast of a tape changes.
    With one_run the lines are known to be a single run, so time going back is a difference.
    """
    lines = path_or_lines
    if isinstance(lines, (str, os.PathLike)):
        with open(lines, encoding="utf-8") as f:
            lines = f.read().splitlines()
    differences, checked = [], 0
    before, tapes = None, {}                         # the last line; the last line of each tape
    for number, line in enumerate(lines, 1):
        if not line.startswith("transfer "):
            continue
        checked += 1
        try:
            v = parse(line)
            want = transfer(*(v[f] for f in ("kind", "full", "count", "last", "cell", "start", "origin",
                                             "zone", "words", "lag", "coast")), fault)
        except (KeyError, ValueError) as error:
            differences.append(f"line {number}: unusable: {error!r}")
            before, tapes = None, {}
            continue
        problems = [f"{f} logged {show(f, v[f])}, expected {show(f, want[f])}" for f in FIELDS if v[f] != want[f]]
        cell, loop = v["cell"], v["loop"]
        if v["zone"] - v["origin"] >= loop:          # the first match is within one loop
            problems.append("zone is a whole loop or more after origin")
        place = v["zone"] % loop
        ahead, *rest = layout(v["kind"], fault)
        if place % cell or loop % cell or not ahead * cell <= place <= loop - sum(rest) * cell:
            problems.append("zone or loop does not fit the layout of a tape")

        if before and v["start"] < before["done"]:
            if one_run:
                problems.append(f"start is before {before['done']}, the end of the last transfer")
            before, tapes = None, {}
        tape = v["kind"] == "punch"
        last = tapes.get(tape)
        if before and before["cell"] != cell or last and any(last[f] != v[f] for f in ("lag", "coast")):
            tapes, last = {}, None
        if last and last["loop"] == loop:            # the same loop: the same layout
            place = new_position(last["origin"], last["start"], last["stop"], cell, last["lag"],
                                 last["coast"], loop, fault)
            if v["origin"] != place:
                problems.append(f"origin logged {v['origin']}, expected {place}")
        before = tapes[tape] = v
        differences += [f"line {number}: {text}" for text in problems]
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
                    out = play(kind, 1, 1, 2 * n, cell, 0, 0, p * TACT // phases + 37, ones, 0, 0)
                    extra += out["extra_sl"]
                    seen[len(out["rows"])] = seen.get(len(out["rows"]), 0) + 1
            table = "  ".join(f"{k}:{100 * seen[k] / total:.1f}%" for k in sorted(seen))
            print(f"{kind:7}{cell:11}{100 * extra / total:14.1f}%   {'-' if kind == 'record' else table}")


def main(args):
    if args == ["--sweep"]:
        sweep()
        return 0
    one_run = args[:1] == ["--one-run"]
    args = args[one_run:]
    if not args:
        print(__doc__)
        return 1
    bad = checked = 0
    for path in args:
        differences, lines = check(path, one_run=one_run)
        for text in differences:
            print(f"{path}: {text}")
        bad, checked = bad + len(differences), checked + lines
    print(f"{checked} transfers checked, {bad} differences")
    return 1 if bad or not checked else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
