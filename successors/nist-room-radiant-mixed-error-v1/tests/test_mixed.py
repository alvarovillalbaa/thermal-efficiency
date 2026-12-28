from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_mixed import check_cover
from mixed import magnitudes, search_side, summarize_failure


class MixedTests(unittest.TestCase):
    def test_endpoints_attain_the_joint_worst_sum_and_tail(self):
        terms = [(5, 2, -1, 2), (-3, 2, 3, -1)]
        for bias in range(-3, 4):
            for jitter in range(4):
                witnesses = [[abs(base + round(Q(raw + slope * (bias + j), denominator)))
                              for (raw, denominator, slope, base), j in zip(terms, js, strict=True)]
                             for js in product(range(-jitter, jitter + 1), repeat=len(terms))]
                actual = magnitudes(terms, bias, jitter)
                self.assertEqual(sum(actual), max(map(sum, witnesses)))
                self.assertEqual(sum(a > 3 for a in actual), max(sum(a > 3 for a in x) for x in witnesses))

    def test_passing_bias_endpoints_can_hide_tail_failure(self):
        terms = [(5, 1, -1, 0), (0, 1, 2, 0)]
        record = search_side(terms, (0, 0), 3, (100, 1), 1, 1, 3)
        self.assertEqual(record["first_failure_uK"], 1)
        self.assertEqual(record["failure_slack"], [91, -1])
        self.assertEqual(check_cover(record, lambda b: magnitudes(terms, b, 1), (0, 0), 3, (100, 1), 3, Counter()), 1)

    def test_no_capacity_when_jitter_alone_fails(self):
        record = search_side([(0, 1, 1, 0)], (0, 0), 2, (10, 0), 3, 1, 5)
        self.assertEqual(summarize_failure({"room": {"positive": record}}), (None, [["room", "positive"]]))
        self.assertEqual(record["passing"], [])

    def test_reject_discontinuous_cover(self):
        record = {"passing": [[1, 2, [2, 1]]], "first_failure_uK": None, "failure_slack": None}
        with self.assertRaisesRegex(ValueError, "contiguous passing cover"):
            check_cover(record, lambda _: [], (0, 0), 2, (2, 1), 2, Counter())


if __name__ == "__main__":
    unittest.main()
