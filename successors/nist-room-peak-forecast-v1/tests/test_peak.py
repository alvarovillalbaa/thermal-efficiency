from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_peak import Case, fit_peak, score_rows, summarize


class PeakForecastTest(unittest.TestCase):
    def example(self):
        return Case("bedroom", datetime(2014, 1, 1, tzinfo=timezone.utc), Q(20),
                    (Q(1), Q(-5), Q(0), Q(1)), (Q(-3, 4), Q(0)))

    def test_fit_targets_peak_including_negative_intermediate_change(self):
        def solver(matrix, target):
            self.assertEqual(matrix[0], [1, -5, 0, 1])
            self.assertEqual(target, [Q(3, 4), Q(-15, 4), 0, Q(3, 4)])
            return [Q(3, 4), 0, 0, 0]

        self.assertEqual(fit_peak([self.example()], solver), [Q(3, 4), 0, 0, 0])

    def test_maximum_uses_common_issue_and_negative_direct_fit_clips(self):
        endpoint = {1: (Q(-1, 2), 0, 0, 0), 12: (Q(1, 8), 0, 0, 0)}
        result = score_rows({"d": [self.example()]}, {"bedroom": endpoint}, {"bedroom": (-1, 0, 0, 0)})
        self.assertEqual(result["d"][0], ("bedroom", Q(3, 4), {"endpoint": Q(1, 8), "multi_lead": Q(1, 2), "direct_peak": 0}, True))

    def test_exact_threshold_abstains_and_exact_limit_is_inside(self):
        rows = [("bedroom", Q(1, 2), {"endpoint": Q(1, 5)}, False),
                ("bedroom", Q(3, 4), {"endpoint": Q(1, 3)}, False)]
        scores = summarize({"d": rows}, Q(1, 2), {"endpoint": Q(1, 3)})
        self.assertEqual(scores["endpoint"]["daily"], {"d": [1, 0]})
