from fractions import Fraction as Q
import unittest

from integer_paths import compile_endpoint, endpoint, integer, recurse, scores, source_scale
from run_lifted import original_runner

basis = original_runner()
Drivers = basis.Drivers


class IntegerPathTests(unittest.TestCase):
    def test_common_source_scale_includes_profile_and_lag_grid(self):
        edge = (Q(9, 5), Q(7, 11), Q(8, 3), Q(4, 9), Q(-3, 7), "all_low")
        plan = {"history_days": 7, "decay_grid": ["0", "7/8", "1"], "horizons_hours": [3, 12]}
        scale = source_scale({"one": {0: edge}}, plan)
        baseline = edge[2]
        profile = (edge[0] + 6 * edge[1]) / 7
        blended = profile + (baseline - profile) * Q(7, 8)**11
        self.assertEqual(Q(integer(blended, scale), scale), blended)

    def test_integer_replay_matches_original_at_extreme_and_interior_carry(self):
        steps = [Drivers(Q(5, 7), Q(1, 3), Q(-2, 5)), Drivers(Q(2, 3), Q(3, 5), Q(4, 7))]
        initial, scale = Q(10, 3), 105
        for gradient in (Q(0), Q(1), Q(7, 11)):
            card = {"intercept_K": Q(2, 3), "coefficients": {"external_gradient_K": gradient,
                    "power_kW": Q(-7, 11), "supply_minus_return_K": Q(1, 13)}}
            reference = basis.check_endpoint(initial, steps, basis.closed_form(card, len(steps)))
            self.assertEqual(recurse(card, initial, steps, scale), reference)
            self.assertEqual(endpoint(initial, steps, compile_endpoint(card, len(steps), scale), scale), reference)

    def test_lifted_ties_and_statistics_match_original(self):
        arms = ["persistence", "hold", "measured_outdoor_only", "measured_hvac_only", "measured_all"]
        records = [dict(zip(arms, map(Q, row), strict=True)) for row in
                   (("0", "3/5", "-3/5", "1/3", "-1/7"), ("-2/3", "2/3", "1/2", "2/3", "-1"))]
        self.assertEqual(scores(records, arms), basis.scores(records, arms))


if __name__ == "__main__":
    unittest.main()
