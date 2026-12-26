"""Printed anchors and negative tests of the timing observation contract."""

import unittest
from collections import Counter

from drum import C53, REV, clock, schedule
from rounding import reference
from timing import steps


class Timing(unittest.TestCase):
    def test_clock(self):
        signals = clock()
        self.assertEqual(
            Counter(r["signal"] for r in signals),
            dict(C2048=2048, C4=4, C53=53, C120=53, C100=53, C50=53, I=6),
        )
        self.assertEqual(
            [b - a for a, b in zip(C53, C53[1:] + [REV])],
            [150000] * 2 + [190000] * 50 + [200000],
        )
        self.assertEqual(REV * 6000, 60 * 10**9)
        self.assertTrue(
            all(0 <= a["ns"] <= b["ns"] < REV for a, b in zip(signals, signals[1:]))
        )
        for r in (r for r in signals if r["signal"] == "C4"):
            self.assertFalse(
                any(
                    r["ns"] <= t["ns"] < r["ns"] + 10000
                    for t in signals
                    if t["signal"] == "C2048"
                )
            )

    def test_multiplier(self):
        for op in (5, 6):
            for row in [None, *range(512)]:
                events = schedule(op, 1, row)
                shifts = [r for r in events if r["event"] in ("sign", "shift")]
                self.assertEqual(
                    [r["group"] for r in shifts],
                    [g for g in range(1, 5) for i in range(9)],
                )
                self.assertEqual([r["step"] for r in shifts], list(range(36)))
                self.assertLess(shifts[-1]["pulse"], 52)
                if row is None:
                    self.assertEqual([r["pulse"] for r in shifts[::9]], [5, 15, 25, 35])
        for bad in (-1, 512):
            with self.assertRaises(ValueError):
                schedule(5, 1, bad)

    def test_t45(self):
        r = reference(0, 0o527000000032, 0o250000000002)
        self.assertEqual(r["raw"], 0o170671777775620)
        self.assertEqual(r["rounded"], 0o170671777775577)
        self.assertEqual(
            [i + 2 for i, v in enumerate(r["selected"]) if v], [2, 4, 6, 35]
        )

    def test_counterexamples(self):
        for x, y in [(3, 5726623062), (5726623062, 3)]:
            r = reference(0, x, y)
            self.assertEqual(
                (r["raw"], r["rounded"], r["once"], r["exact"]), (31, 0, 1, 1)
            )
        r = reference(217419500032, 11366871931, 34650874252)
        self.assertEqual((r["once"], r["exact"]), (3300866257, 3300866256))

    def test_division(self):
        for phase in (2, 3):
            times = [r["ns"] for r in schedule(7, phase) if r["event"] == "remainder"]
            self.assertEqual([b - a for a, b in zip(times, times[1:])], [380000] * 17)
        self.assertEqual(sum(r["event"] == "transfer" for r in schedule(7, 4)), 36)
        self.assertEqual(schedule(7, 4)[-1]["ns"], 39920000)

    def test_missing_and_reordered(self):
        for ids in ((1,), (2, 1), (1, 1)):
            with self.assertRaises(ValueError):
                steps(iter([[6, 1, i] for i in ids]), 6, 1, [1, 2])


if __name__ == "__main__":
    unittest.main()
