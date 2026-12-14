from datetime import datetime, timedelta, timezone
from itertools import combinations, pairwise
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_tail_spacing import suffix_gain
from tail import conditional, decide


PLAN = {"hard_tail_axis": 1, "mae_weight_pairs": [[1, 0], [0, 1], [1, 1]], "bedroom_tail_weights_uK": [0, 10]}


def hours(*values):
    epoch = datetime(2030, 1, 1, tzinfo=timezone.utc)
    return [epoch + timedelta(hours=h) for h in values]


class TailTests(unittest.TestCase):
    def test_negative_tail_gain_can_be_used_with_surplus(self):
        self.assertEqual(conditional([5, 6, 100], [1, 1, -1], [0, 1, 2], 1), (111, [0, 1, 2]))

    def test_tail_threshold_excludes_highest_unconstrained_gain(self):
        self.assertEqual(conditional([10, 0, 100], [1, 1, -1], [0, 0, 2], 1), (10, [0]))
        self.assertEqual(conditional([10, 0, 100], [1, 1, -1], [0, 0, 2], 2), (None, []))

    def test_conditional_recurrences_match_complete_enumeration(self):
        times = hours(0, 3, 5, 7, 11)
        gains = [(7, 1, 0, 0), (-1, -1, 0, 0), (6, 0, 0, 0), (8, -1, 0, 0), (0, 1, 0, 0)]
        gap = timedelta(hours=5)
        for demand in range(-2, 4):
            candidates = [pick for n in range(6) for pick in combinations(range(5), n)
                          if all(times[j] - times[i] >= gap for i, j in pairwise(pick))
                          and sum(gains[i][1] for i in pick) >= demand]
            expected = max((sum(gains[i][0] for i in pick) for pick in candidates), default=None)
            value, chosen = conditional([g[0] for g in gains], [g[1] for g in gains], [0, 0, 1, 1, 3], demand)
            self.assertEqual(value, expected)
            self.assertEqual(suffix_gain(times, gains, gap, (1, 0, 0, 0), 1, demand), expected)
            if expected is not None:
                self.assertIn(tuple(chosen), candidates)

    def test_joint_witness_uses_one_schedule_for_all_budgets(self):
        gains = [(3, 1, 5, 1), (9, -1, 9, 0)]
        result = decide(hours(0, 1), gains, [3, 1, 5, 1], 2, PLAN)
        self.assertEqual((result["status"], result["attained_gain"]), ("feasible", [3, 1, 5, 1]))

    def test_conditional_weight_can_exclude_when_each_axis_alone_passes(self):
        gains = [(7, 1, 0, 0), (0, 1, 7, 0)]
        result = decide(hours(0, 1), gains, [4, 1, 4, 0], 2, PLAN)
        self.assertEqual(result["status"], "excluded")
        self.assertEqual(result["trials"][-1], {"weights": (1, 0, 1, 0), "conditional_maximum": 7, "target": 8})
