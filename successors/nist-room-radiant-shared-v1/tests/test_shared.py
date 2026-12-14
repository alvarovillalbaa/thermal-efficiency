from itertools import product
import unittest

from audit_shared import score_options, use_budgets
from shared import action_costs, certificate, totals


class SharedScheduleTests(unittest.TestCase):
    def test_each_slot_uses_measured_or_driver_for_both_rooms(self):
        rows = {0: ((10, -5), (3, -2)), 1: ((8, 7), (5, -9)), 3: ((4, -30), (2, -2))}
        calendar = [(0, 1), (2, 3), (4, 5)]
        expected = [((11, 1, 9, 0), (15, 1, 14, 1)),
                    ((4, 0, 30, 1), (2, 0, 2, 0)),
                    ((0, 0, 0, 0), (0, 0, 0, 0))]
        self.assertEqual(action_costs(rows, calendar, (5, 7)), expected)
        self.assertEqual(use_budgets(score_options(rows, calendar), (5, 7)), expected)

    def test_equal_tail_cutoff_is_allowed(self):
        rows = {0: ((5, 6), (3, 4))}
        self.assertEqual(action_costs(rows, [(0, 1)], (5, 4)), [((3, 0, 4, 0), (5, 0, 6, 1))])

    def test_joint_separation_even_though_each_room_can_pass(self):
        costs = [((4, 0, 9, 0), (9, 0, 4, 0))]
        cap = (6, 0, 6, 0)
        self.assertEqual(certificate(costs, cap, [(1, 0, 0, 0), (0, 0, 1, 0)]), {"status": "indeterminate"})
        result = certificate(costs, cap, [(1, 0, 1, 0)])
        self.assertEqual(result, {"status": "refuted", "weights": (1, 0, 1, 0),
                                  "weighted_minimum": 13, "weighted_budget": 12})

    def test_witness_reaches_exact_budget_and_picks_early_at_tie(self):
        costs = [((4, 0, 5, 0), (4, 0, 9, 0)), ((1, 0, 4, 1), (1, 0, 3, 0))]
        out = certificate(costs, (5, 0, 8, 0), [(1, 0, 0, 0), (1, 0, 1, 0)])
        self.assertEqual(out["status"], "witness")
        self.assertEqual(out["choices"], "01")
        self.assertEqual(totals(costs, (0, 1)), out["totals"])

    def test_weighted_refutation_agrees_with_all_small_schedules(self):
        costs = [((4, 1, 8, 0), (8, 0, 4, 1)), ((1, 0, 5, 0), (6, 0, 2, 0))]
        out = certificate(costs, (5, 0, 5, 0), [(1, 2, 1, 2)])
        self.assertEqual(out["status"], "refuted")
        self.assertEqual(min(sum(x*w for x,w in zip(totals(costs, schedule), out["weights"], strict=True))
                             for schedule in product((0, 1), repeat=len(costs))), out["weighted_minimum"])
