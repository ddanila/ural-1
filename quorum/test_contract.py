"""Contract checks use synthetic faults and the actual process boundary."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from cases import OPEN, arithmetic_cases, controls, number, validate
from compare import compare, count, matrix
from main import accepted, collect, judge
from runners import counter, encoded
from tacts import fold, retry


class Contract(unittest.TestCase):
    def setUp(self):
        self.cases = {c["id"]: c for c in (*arithmetic_cases(0), *controls())}

    def test_width(self):
        for value in ("4000", "02", "0008", "-001"):
            with self.assertRaises(ValueError):
                number(value, 11)
        for key, value in (("s", 1 << 37), ("phi", 2), ("extra", -1)):
            with self.assertRaises(ValueError):
                encoded(key, value)
        for alteration in ({"id": "../unsafe"}, {"limit": 1}, {"expected": {"s": "1"}}):
            with self.assertRaises(ValueError):
                validate(self.cases["cancel"] | alteration)

    def test_observation_boundary(self):
        case = self.cases["one-seventh"]
        traces = collect(case)
        self.assertIsNone(traces["EMURAL"][0]["extra"])
        result = compare(case, traces)
        self.assertEqual(result["fields"]["07"]["extra"]["four_seen"], 0)
        self.assertEqual(result["fields"]["07"]["extra"]["three_seen"], 4)
        self.assertEqual(result["fields"]["07"]["pc"]["two_seen"], 4)
        self.assertEqual(result["splits"][0]["tact"], 3)
        traces.pop("RTL")
        with self.assertRaisesRegex(ValueError, "missing runner"):
            compare(case, traces)

    def test_signed_zero(self):
        case = self.cases["minus-zero"]
        traces = collect(case)
        self.assertEqual(traces["C"][0]["r"], "400000000000")
        traces["RTL"][0]["r"] = "000000000000"
        self.assertEqual(compare(case, traces)["splits"][0]["field"], "r")
        case = self.cases["one-seventh"]
        traces = collect(case)
        traces["RTL"][-1]["r"] = "400000000000"
        raw = compare(case, traces)["cleared_r"][0]
        self.assertTrue(raw["ambiguous"])
        self.assertEqual(raw["raw"]["RTL"], "400000000000")
        self.assertEqual(raw["reported"]["RTL"], "000000000000")

    def test_split(self):
        votes = count({"a": 1, "b": 1, "c": 1, "d": 0})
        self.assertEqual((votes["two"], votes["three"], votes["four"]), (3, 1, 0))
        with TemporaryDirectory() as tmp:
            case = self.cases["one-seventh"]
            for allow in ({}, accepted()):
                if allow:
                    allow["one-seventh"]["observations"][0]["values"]["C"] = (
                        "0000000000000"
                    )
                self.assertEqual(judge(case, allow, Path(tmp))["status"], "failed")

    def test_repeated_fetch(self):
        # The two stores drawn in fig. 12.28, then both ends of the estimate.
        for store, fetch, expected in (
            (0o110, 0o100, True),
            (0o200, 0o101, False),
            (0o100, 0o100, True),
            (0o76, 0o100, False),
            (0o66, 0, True),
            (0o70, 0, False),
            (0o50, 0o1776, True),
            (0o52, 0o1776, False),
        ):
            self.assertEqual(retry(store, fetch), expected, (store, fetch))

    def test_idle_tacts(self):
        base = dict.fromkeys(("s", "r", "extra", "omega", "phi", "f", "device"), 0)
        base |= dict(original=0, writes=[], io=[], stop="none", origin=0o77)
        store = base | dict(
            decoder=0o16, idle="none", done=0, pc=0o100, command=0, writes=[[0o110, 1]]
        )
        idle = base | dict(decoder=0, idle="retry", done=1, pc=0o100, command=5)
        folded = fold([store, idle])
        self.assertEqual([r["command"] for r in folded], [5])
        self.assertEqual(folded[0]["writes"], [[0o110, 1]])
        for rows in (
            [store | {"done": 1}],
            [store | {"writes": [[0o200, 1]]}, idle],
            [store, idle | {"s": 1}],
            [store, idle | {"idle": "skip"}],
            [store, idle | {"pc": 0o101}],
        ):
            with self.assertRaises(ValueError):
                fold(rows)

    def test_loop_counter(self):
        for f, expected in ((0o7777, 0), (0o3777, 0), (0o7776, 0o7776), (0, 0)):
            self.assertEqual(counter(f), expected)

    def test_open(self):
        with TemporaryDirectory() as tmp:
            case = dict(self.cases["cancel"], source="open", reading=next(iter(OPEN)))
            rec = judge(case, {}, Path(tmp))
            self.assertEqual(rec["status"], "unresolved")
            self.assertFalse(any(row["totals"] for row in matrix([rec]).values()))
