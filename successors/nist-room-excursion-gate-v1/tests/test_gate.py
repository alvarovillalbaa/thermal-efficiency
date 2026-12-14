"""Authored exact-score and policy recount checks."""

from fractions import Fraction as Q
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_gate import audit_rank, critical_dates, sorted_counts
from bands import Group
from gate import cutoff, first_errors, score


ROOMS = (Group("a", 1), Group("b", 1))


def record(predicted, actual):
    return {"age_aware": predicted - actual, "persistence": -actual}


class GateTests(unittest.TestCase):
    def test_strict_ties_and_no_excursion_days(self):
        values = [Q(1, 9), Q(1, 9), Q(1, 8), None, None]
        chosen = cutoff(values, Q(1, 3))
        self.assertEqual(chosen["rank"], 2)
        self.assertEqual(chosen["strict_cutoff_K"], Q(1, 9))
        self.assertEqual(chosen["calibration_days_below_cutoff"], 0)
        self.assertEqual(audit_rank(values, Q(1, 3)), chosen)
        self.assertIsNone(cutoff(values, Q(3, 4))["strict_cutoff_K"])

    def test_zero_rank_abstains_and_truth_at_half_kelvin_is_inside(self):
        days = {"d": {ROOMS[0]: [record(Q(0), Q(1, 2))], ROOMS[1]: [record(Q(1, 10), Q(-1))]}}
        self.assertEqual(cutoff([Q(0)], Q(1, 10))["strict_cutoff_K"], 0)
        observed = score(days, ROOMS, "age_aware", Q(1, 2), {"both": Q(1, 10)})
        self.assertEqual((observed["declarations"], observed["false_declarations"]), (1, 0))

    def test_daily_union_counts_one_day_with_multiple_errors(self):
        days = {"d": {r: [record(Q(1, 10), Q(1)), record(Q(1, 9), Q(-1))] for r in ROOMS}}
        observed = score(days, ROOMS, "age_aware", Q(1, 2), {"a": Q(1, 5), "b": Q(1, 5)})
        self.assertEqual(observed["false_declarations"], 4)
        self.assertEqual(observed["days_with_false_declarations"], 1)

    def test_all_assessments_match_independent_count_on_authored_data(self):
        random = Random(10480)
        days = {str(d): {r: [record(Q(random.randrange(-10, 11), 10), Q(random.randrange(-10, 11), 10))
                             for _ in range(9)] for r in ROOMS} for d in range(80)}
        arm, limit = "age_aware", Q(1, 2)
        for split in (False, True):
            values = first_errors(days, ROOMS, arm, limit, split)
            self.assertEqual(values, critical_dates(days, ROOMS, arm, limit, split))
            for budget in (Q(1, 40), Q(1, 20), Q(1, 10), Q(1, 5), Q(3, 4)):
                thresholds = {}
                for k, v in values.items():
                    ranks = cutoff(v, budget)
                    self.assertEqual(ranks, audit_rank(v, budget))
                    thresholds[k] = ranks["strict_cutoff_K"]
                self.assertEqual(score(days, ROOMS, arm, limit, thresholds),
                                 sorted_counts(days, ROOMS, arm, limit, thresholds))
