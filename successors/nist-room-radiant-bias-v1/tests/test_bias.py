from fractions import Fraction
import unittest

from audit_bias import check_cover
from bias import first_failure, nearest_even, point, upper


class BiasTests(unittest.TestCase):
    def test_integer_rounding_matches_ties_to_even(self):
        self.assertEqual([nearest_even(n, 2) for n in range(-9, 10)],
                         [round(Fraction(n, 2)) for n in range(-9, 10)])

    def test_interior_tail_failure_is_preserved(self):
        terms = [(4, 1, -1, 0), (0, 1, 3, 0)]
        record = first_failure(terms, (0, 0), 2, (100, 1), 1, 2)
        self.assertEqual(record["first_failed_magnitude_uK"], 1)
        self.assertEqual(record["failing_slack"], [94, -1])
        self.assertEqual(check_cover(record, lambda x: point(terms, (0, 0), x, 2)[2], (0, 0), 2, (100, 1), 2), 1)

    def test_convex_bound_handles_alternating_endpoint_errors(self):
        a, b = (101, 2, [100, 0]), (101, 2, [0, 100])
        self.assertEqual(upper(a, b, 10, (1, 1)), (103, 3))

    def test_unchanged_budget_allows_full_cover(self):
        record = first_failure([], (10, 1), 10, (10, 1), -1, 5)
        self.assertEqual(record, {"safe_intervals": [[0, 5, [0, 0]]],
                                  "first_failed_magnitude_uK": None, "failing_slack": None})

    def test_forged_gap_is_refused(self):
        record = {"safe_intervals": [[0, 2, [0, 0]], [4, 5, [0, 0]]],
                  "first_failed_magnitude_uK": None, "failing_slack": None}
        with self.assertRaisesRegex(ValueError, "contiguous complete integer bias cover"):
            check_cover(record, lambda x: [], (10, 1), 5, (10, 1), 5)


if __name__ == "__main__":
    unittest.main()
