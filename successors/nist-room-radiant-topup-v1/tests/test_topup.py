from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q
from types import SimpleNamespace
import unittest

from run_topup import HERE, read
from topup import additions, budgets, hindsight


PLAN = read(HERE / "protocol.json")
ISSUE = datetime(2013, 12, 21, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)


class TopUpTest(unittest.TestCase):
    def test_tail_ties_remain_inside_the_original_allowance(self):
        rows = {i: ((11 if i == 0 else 10, -10), (10, -10)) for i in range(20)}
        hourly = {r: {"MAE_K": Q(10, 10**6), "p95_K": Q(10, 10**6)} for r in ("a", "b")}
        self.assertEqual(budgets(rows, hourly, ("a", "b"), (), (0, 0))[:2],
                         ([200, 1, 200, 1], [201, 1, 200, 0]))

    def test_equal_lower_bound_and_joint_witness(self):
        choices = [(0, (8, 0, -2, 0)), (1, (7, 1, 4, 0)), (2, (3, 0, 5, 0))]
        result = hindsight(PLAN, [4, 4, 4, 4], [14, 5, 6, 3], choices)
        self.assertEqual(result["lower_bound"], 2)
        self.assertEqual(result["coordinate_lower_bounds"], [2, 1, 1, 0])
        self.assertEqual(result["extra"], [0, 1])

    def test_hindsight_retains_gap_if_coordinate_bounds_are_insufficient(self):
        gains = [(0, (4, 0, 0, 0)), (1, (0, 0, 4, 0))]
        result = hindsight(PLAN, [0, 0, 0, 0], [4, 0, 4, 0], gains)
        self.assertEqual(result["lower_bound"], 1)
        self.assertEqual(result["extra"], [0, 1])

    def test_budget_release_and_read_order(self):
        times = [ISSUE + i * HOUR for i in range(8)]
        calendar = list(zip(times[::2], times[1::2], strict=True))
        baseline = times[1::2]
        observed = []
        seen_by_score = []

        def risk(issue, last):
            self.assertLess(last[0], issue)
            seen_by_score.append((issue, last[0]))
            return 30_000

        def sample(issue):
            observed.append(issue)
            return None if issue == times[3] else (1, 2)

        extras = additions(calendar, baseline, dict.fromkeys(times), risk, sample,
                           "gap_disagreement", 25, Q(1, 2))
        self.assertEqual(extras, [times[2], times[6]])
        self.assertEqual(observed, sorted([*baseline, *extras]))
        self.assertEqual(seen_by_score, [(times[2], times[1]), (times[6], times[5])])

    def test_air_ramp_uses_the_immediately_preceding_air_reading(self):
        times = [ISSUE + i * HOUR for i in range(4)]
        tape = dict(zip(times, map(lambda b: SimpleNamespace(start=(0, b)), [0, 10, 26_000, 30_000])))
        self.assertEqual(additions([tuple(times[:2]), tuple(times[2:])], [times[1], times[3]], tape,
                                   None, lambda t: None, "air_ramp", 25, Q(1)), [times[2]])
