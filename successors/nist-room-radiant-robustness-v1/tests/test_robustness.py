from fractions import Fraction as Q
from itertools import product
import unittest

from robustness import costs, endpoint_error, fixed_limit, schedule_slack


class RadiantRobustnessTests(unittest.TestCase):
    def test_endpoint_matches_exhaustive_integer_perturbations(self):
        for center, gain, offset, radius in product(range(-3, 4), range(-2, 3), range(-2, 3), range(6)):
            exact = max(abs(offset + round(Q(center + gain * d, 2))) for d in range(-radius, radius + 1))
            self.assertEqual(endpoint_error(center, 2, gain, offset, radius), exact)

    def test_half_even_ties_and_no_model_gain(self):
        self.assertEqual(endpoint_error(1, 2, 0, 3, 100), 3)
        self.assertEqual(endpoint_error(3, 2, 0, 3, 100), 5)

    def test_additional_candidate_gain_equals_direct_scoring(self):
        driver = {0: (6, 4), 1: (1, 5), 2: (3, 2)}
        radiant = {0: (2, 3), 1: (4, 7), 2: (3, 1)}
        limits = ([3, 4], [8, 1, 10, 1])
        needed, gains = costs(driver, radiant, limits, {0}, driver)
        self.assertEqual(needed, [-2, -1, 0, 0])
        self.assertEqual(gains, [(-3, -1, -2, 0), (0, 0, 1, 0)])
        self.assertEqual(schedule_slack(driver, radiant, limits, {0, 1}), [-1, 0, -2, 0])

    def test_fixed_boundary_and_censored_ceiling(self):
        self.assertEqual(fixed_limit(lambda r: [3 - r, 0], 100),
                         {"passes_uK": 3, "passing_slack": [0, 0],
                          "fails_uK": 4, "failing_slack": [-1, 0]})
        self.assertIsNone(fixed_limit(lambda r: [3 - r], 2)["fails_uK"])

    def test_fixed_zero_radius_and_nominal_failure(self):
        self.assertEqual(fixed_limit(lambda r: [0, -r], 50)["passes_uK"], 0)
        with self.assertRaises(ValueError):
            fixed_limit(lambda r: [-1, 0], 50)
