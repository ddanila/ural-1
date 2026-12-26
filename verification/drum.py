"""Nominal Ural drum time in integer ns. See evidence/timing.md."""

from bisect import bisect_right

REV = 10_000_000
C53 = [0, 150_000] + [300_000 + 190_000 * i for i in range(51)]
CONTROL = {1: 1, 2: 2, 3: 51, 4: 52, 5: 53}


def clock():
    rows = []

    def add(t, name, index, width):
        rows.append(dict(ns=t, signal=name, index=index, width_ns=width))

    for n, t in enumerate(C53, 1):
        add(t, "C53", n, [2500, 3000])
        for w in (50, 100, 120):
            add(t, f"C{w}", n, w * 1000)
    for i, n in CONTROL.items():
        add(C53[n - 1], "I", i, 120000)
    add(C53[-1] + 120000, "I", 6, 50000)
    # Fig. 7.2. Interpolate the 512 leading edges within each group.
    for group in range(4):
        start = 334000 + group * 1895000
        add(start - 10000, "C4", group + 1, [8000, 10000])
        for k in range(512):
            add(start + k * 1873000 // 512, "C2048", group * 512 + k + 1, [2500, 3000])
    return sorted(rows, key=lambda x: x["ns"])


def schedule(op, phase, row=None):
    """Pulse edges relative to instruction start. row=None replays fig. 8.34."""
    events = []

    def emit(n, edge, event, source, **extra):
        events.append(
            dict(
                ns=(phase - 1) * REV + C53[n - 1] + edge * 1000,
                tact=phase,
                pulse=n,
                edge_us=edge,
                event=event,
                source=source,
                **extra,
            )
        )

    if op in (5, 6) and phase == 1:
        emit(1, 120, "prepare", "T137/T141")
        if op == 6:
            emit(2, 50, "clear-s", "T141")
        for group in range(4):
            first = 5 + 10 * group
            if row is not None:
                if not 0 <= row < 512:
                    raise ValueError("drum row")
                # Explicit engineering convention for B2 latency, not a measured delay.
                read = 334000 + group * 1895000 + row * 1873000 // 512
                first = bisect_right(C53, read) + 1
            for j in range(9):
                step = group * 9 + j
                n = first + j
                emit(
                    n,
                    50,
                    "shift" if step else "sign",
                    "T137–139",
                    step=step,
                    group=group + 1,
                )
                emit(
                    n,
                    120 if step else 100,
                    "gate" if step else "sign-latch",
                    "T137–139",
                    step=step,
                )
        emit(52, 50, "clear-r", "T140")
        emit(52, 120, "negative-round", "T140")
        emit(53, 120, "finish", "T140–141")
    elif op == 7 and phase == 1:
        emit(1, 120, "reset", "T144")
        emit(2, 100, "save-sign", "T142")
        emit(51, 120, "subtract", "T142")
        emit(53, 100, "test-phi-k", "T142/T144")
    elif op == 7 and phase in (2, 3):
        for i in range(18):
            emit(4 + 2 * i, 50, "quotient-shift", "T145–148", step=i + 1)
            emit(4 + 2 * i, 120, "remainder", "T145–148", step=i + 1)
        if phase == 3:
            emit(53, 120, "pre-round-phi", "T149")
    elif op == 7 and phase == 4:
        emit(1, 50, "clear-r", "T149")
        for i in range(36):
            emit(i + 3, 50, "transfer", "T149–150", step=i + 1)
        emit(51, 120, "restore-sign", "T149")
        emit(52, 120, "apply-phi", "T149")
        emit(53, 120, "finish", "T151")
    else:
        raise ValueError("invalid operation or phase")
    if any(a["ns"] >= b["ns"] for a, b in zip(events, events[1:])):
        raise ValueError("out of order pulses")
    return events
