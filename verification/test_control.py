"""Regression checks for missing observations, empty assumptions and export widths."""

import ast
import unittest
from copy import deepcopy
from bridge import bound, render
from control import compare, fixtures, MODELS, CONTROL, REGS


class Contract(unittest.TestCase):
    def test_reference(self):
        for expr in ("4294967295 + 1", "65536 * 65536", "1 // 0", "1 % x"):
            with self.assertRaises(ValueError):
                bound(ast.parse(expr, mode="eval").body, {"x": 4}, {})
        for sv in (False, True):
            self.assertIn("?", render(ast.parse("1 - 2", mode="eval").body, sv))

    def test_incomplete(self):
        case = next(x for x in fixtures() if x["id"] == "modify")
        row = dict.fromkeys((*CONTROL, *REGS, "stored", "active"), 0)
        row["stop"] = "halt"
        traces = {n: [dict(row)] for n in MODELS}
        self.assertEqual(compare(case, traces)[1], [])
        for name in MODELS:
            for field in CONTROL:
                sample = deepcopy(traces)
                sample[name][0][field] = None
                with self.assertRaises(ValueError):
                    compare(case, sample)
                sample[name][0][field] = "changed"
                self.assertEqual(compare(case, sample)[1][0]["field"], field)
            with self.assertRaises(ValueError):
                compare(case, {n: t for n, t in traces.items() if n != name})


if __name__ == "__main__":
    unittest.main()
