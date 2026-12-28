from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from spacing import classify, maximum_weight, search, weight_grid
from audit_spacing import suffix_max


PLAN = {"reference_spacings_utc_h": [20, 48], "mae_weight_pairs": [[1, 1]],
        "tail_weight_uK": [0], "maximum_inverse_probes": 10}


def timestamps(*hours):
    start = datetime(2030, 1, 1, tzinfo=timezone.utc)
    return [start + timedelta(hours=i) for i in hours]


class SpacingTests(unittest.TestCase):
    def test_weighted_schedule_skips_middle(self):
        values = [3, 10, 8]
        self.assertEqual(maximum_weight(values, [0, 0, 1]), (11, [0, 2]))
        self.assertEqual(suffix_max(timestamps(0, 1, 2), values, timedelta(hours=2)), 11)

    def test_joint_exclusion_can_require_two_coordinates(self):
        times = timestamps(0, 1)
        gains = [(4, 0, 0, 0), (0, 0, 4, 0)]
        needed = [4, 0, 4, 0]
        result = classify(times, gains, needed, 2, weight_grid(PLAN), [0, 1])
        self.assertEqual(result, {"status": "excluded", "weights": (1, 0, 1, 0),
                                  "maximum_weighted_gain": 4, "required_weighted_gain": 8})

    def test_elapsed_gap_and_sharp_integer_frontier(self):
        times = timestamps(0, 1, 5)
        gains = [(2, 0, 0, 0)] * 3
        result = search(PLAN, times, gains, [4, 0, 0, 0], [t.isoformat() for t in times[:2]])
        self.assertEqual((result["largest_feasible_h"], result["first_excluded_h"], result["exact"]), (5, 6, True))

    def test_satisfied_baseline_has_unbounded_spacing(self):
        result = search(PLAN, timestamps(0, 2), [(5, 0, 0, 0)] * 2, [-1, 0, 0, 0], [])
        self.assertEqual(result["status"], "unbounded_spacing")
        self.assertEqual(result["trials"]["48"]["extra_issues"], [])

    def test_scalar_schedule_can_discard_adverse_reads(self):
        self.assertEqual(maximum_weight([-10, -3, 0], [0, 1, 2]), (0, []))
