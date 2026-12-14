from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_19h import check_exclusion, takes
from schedule_tree import choose_weights, examine, following


def times(*elapsed):
    origin = datetime(2030, 1, 1, tzinfo=timezone.utc)
    return [origin + timedelta(hours=h) for h in elapsed]


WEIGHTS = [(1, 0, 1, 0), (1, 0, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)]


class BranchTests(unittest.TestCase):
    def test_excludes_jointly_when_scalar_support_reaches_target(self):
        slots = times(0, 1)
        gains = [(4, 1, 0, 0), (0, 1, 4, 0)]
        needed = [2, 1, 2, 0]
        result = examine(slots, gains, needed, 2, WEIGHTS, 40)
        self.assertEqual(result["status"], "excluded")
        proof = result["exclusion_tree"]
        self.assertEqual(proof[0], 0)
        self.assertEqual(check_exclusion(proof, slots, gains, needed, 2, WEIGHTS), 2)
        with self.assertRaisesRegex(ValueError, "complete two-way"):
            check_exclusion(proof[:-1], slots, gains, needed, 2, WEIGHTS)

    def test_exact_spacing_in_both_chronology_reconstructions(self):
        slots = times(0, 1, 19, 37, 38)
        self.assertEqual(following(slots, 19), takes(slots, 19))
        self.assertEqual(following(slots, 19), [2, 3, 4, 5, 5])

    def test_finds_joint_feasible_schedule(self):
        result = examine(times(0, 1, 5), [(3, 1, 0, 0), (10, 0, 0, 0), (0, 0, 6, 0)],
                         [3, 1, 6, 0], 5, WEIGHTS, 40)
        self.assertEqual(result["status"], "feasible")
        self.assertEqual(result["attained_gain"], [3, 1, 6, 0])

    def test_cap_reports_unresolved(self):
        result = examine(times(0, 1), [(4, 1, 0, 0), (0, 1, 4, 0)], [2, 1, 2, 0], 2, WEIGHTS, 1)
        self.assertEqual(result, {"status": "unresolved", "nodes": 1})

    def test_weight_selection_uses_relative_gap(self):
        trials = [{"conditional_maximum": 10, "target": 9, "weights": [1, 0, 1, 0]},
                  {"conditional_maximum": 101, "target": 100, "weights": [2, 0, 1, 0]}]
        self.assertEqual(choose_weights(trials, 1)[0], (2, 0, 1, 0))
