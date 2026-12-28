from datetime import datetime, timedelta
import unittest

from run_radius import examine, minimize_count
from audit_radius import validate_decision


class RadiusTests(unittest.TestCase):
    def test_fifth_axis_counts_every_extra_request(self):
        origin = datetime(2016, 1, 1)
        times = [origin + timedelta(hours=h) for h in (0, 1, 19)]
        gains = [(4, 1, 0, 0, -1), (90, 1, 0, 0, -1), (5, 1, 0, 0, -1)]
        vectors = [(1, 0, 0, 0, 0), (1, 0, 0, 0, 4), (0, 0, 0, 0, 1)]
        needed = [9, 2, 0, 0, -2]
        yes = examine(times, gains, needed, 19, vectors, 50)
        self.assertEqual(yes["attained_gain"], [9, 2, 0, 0, -2])
        verify = lambda r, goal: validate_decision(r, times, gains, goal, 19, vectors, 50, score=lambda _: [0])
        smaller = [9, 2, 0, 0, -1]
        no = examine(times, gains, smaller, 19, vectors, 50)
        self.assertEqual(verify(yes, needed)["extra_reads"], 2)
        self.assertGreater(verify(no, smaller)["excluded_leaves"], 0)
        with self.assertRaisesRegex(ValueError, "literal witness"):
            verify(yes, smaller)

    def test_minimum_uses_attained_count_and_one_below(self):
        def resolve(cap):
            if cap == 4:
                return {"status": "feasible", "extra_issues": [1, 2, 3]}
            self.assertEqual(cap, 2)
            return {"status": "excluded"}
        initial = {"extra_issues": list(range(5))}
        result = minimize_count(resolve, initial, 6)
        self.assertEqual(result["minimum_count_bounds"], [3, 3])
        self.assertEqual([t["cap"] for t in result["trials"]], [4, 2])

    def test_unresolved_cap_and_exhausted_trial_limit_leave_interval_open(self):
        initial = {"extra_issues": [1, 2, 3]}
        self.assertEqual(minimize_count(lambda _: {"status": "unresolved"}, initial, 6)["minimum_count_bounds"],
                         [0, 3])
        self.assertEqual(minimize_count(lambda _: {"status": "feasible", "extra_issues": [1, 2]}, initial, 1)
                         ["minimum_count_bounds"], [0, 2])
