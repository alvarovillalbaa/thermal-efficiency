"""Cover trajectory, strict threshold and UTC rollover behavior."""

from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_path import literal_window, verify_scores
from path_gate import Window, day_scores, excursion, summarize
from run_path import cutoff


def window(values, score=Q(1, 10)):
    return Window(Q(20), tuple(map(Q, values)), score)


class PathGateTests(unittest.TestCase):
    def test_intermediate_excursion_followed_by_recovery(self):
        self.assertEqual(excursion(window(("1/2", "-3/5", "0")), Q(1, 2)), (False, 2))
        self.assertEqual(excursion(window(("-1/2", "1/2")), Q(1, 2)), (False, None))
        self.assertEqual(excursion(window(("0", "3/5")), Q(1, 2)), (True, 2))

    def test_path_truth_can_tighten_the_daily_order_statistic(self):
        days = {"a": {"living": [window(("3/5", "0"), Q(1, 20)), window(("0", "3/5"), Q(1, 5))]},
                "b": {"bedroom": [window(("0", "0"))]}}
        scores = day_scores(days, Q(1, 2))
        self.assertEqual(cutoff(scores["endpoint"], Q(1, 2))["strict_cutoff_K"], Q(1, 5))
        self.assertEqual(cutoff(scores["path"], Q(1, 2))["strict_cutoff_K"], Q(1, 20))

    def test_strict_cutoff_and_separate_failure_denominators(self):
        days = {"a": {"living": [window(("3/5", "0")), window(("0", "3/5"), Q(1, 5))]},
                "b": {"living": [window(("0", "0"), Q(0))]}}
        thresholds = {"endpoint": Q(1, 5), "path": Q(1, 10)}
        result = summarize(days, Q(1, 2), thresholds)
        self.assertEqual(result["totals"]["endpoint_false_endpoints"], 0)
        self.assertEqual(result["totals"]["endpoint_false_paths"], 1)
        self.assertEqual(result["days_with"]["endpoint_declarations"], 2)
        self.assertEqual(result["days_with"]["path_declarations"], 1)
        verify_scores({"a": {"living": [(Q(1, 10), False, 1), (Q(1, 5), True, 2)]},
                       "b": {"living": [(Q(0), False, None)]}}, result, thresholds)

    def test_stale_and_trajectory_labels_cross_midnight(self):
        finish = datetime(2015, 2, 2, tzinfo=timezone.utc)
        raw = {finish + timedelta(hours=-i): {"living": str(20 + i)} for i in range(8)}
        self.assertEqual(literal_window(raw, finish, "living", 3), (Q(25), (-2, -3, -4)))
