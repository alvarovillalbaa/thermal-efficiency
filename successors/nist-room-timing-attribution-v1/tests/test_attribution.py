from fractions import Fraction as Q
from itertools import product
import unittest

from attribution import Endpoint, composition, contributions, errors, power_regime
from audit import permutations_averaged


class AttributionTest(unittest.TestCase):
    def test_mixed_errors_match_direct_inputs(self):
        keys = ("external_gradient_K", "power_kW", "supply_minus_return_K")
        old = dict(zip(keys, map(Q, (1, 2, 3)), strict=True))
        new = dict(zip(keys, map(Q, (-3, 1, 4)), strict=True))
        cards = [{"intercept_K": Q(i), "coefficients": dict(zip(keys, map(Q, coeff), strict=True))}
                 for i, coeff in enumerate(((1, 2, 1), (0, -1, 2)))]
        expected = []
        for card, hvac, weather in product(cards, (old, new), (old, new)):
            values = dict(hvac, external_gradient_K=weather["external_gradient_K"])
            expected.append(Q(-2) + card["intercept_K"] +
                            sum(c * values[k] for k, c in card["coefficients"].items()))
        self.assertEqual(errors(Q(-2), old, new, cards), tuple(expected))

    def test_shapley_mixed_interactions_and_order_average(self):
        losses = list(map(Q, (1, 3, 2, 6, 7, 1, 4, 1)))
        actual = contributions(losses)
        self.assertEqual(actual, permutations_averaged(losses))
        self.assertEqual(sum(actual.values()), Q(0))
        self.assertNotEqual(actual["hvac"], Q(0))

    def test_power_threshold_and_overlap_residual(self):
        self.assertEqual(power_regime({"power_kW": Q("0.2")}, {"power_kW": Q("0.201")}, Q("0.2")),
                         "low_to_high")
        def r(regime, delta):
            return Endpoint(2, regime, (Q(0),) * 7 + (Q(delta),))
        y1 = [r("low_to_low", 1)] * 2 + [r("high_to_low", 2)]
        y2 = [r("low_to_low", 3)] * 3 + [r("high_to_high", 1)]
        out = composition(y1, y2, 2, True)
        self.assertEqual(out["supported_issues"], [2, 3])
        self.assertEqual(out["frequency_shift_K"], Q(1, 6))
        self.assertEqual(out["within_stratum_shift_K"], Q(17, 12))
        self.assertEqual(out["lower_support_shift_K"], Q(-5, 12))
        self.assertEqual(out["total_shift_K"], Q(7, 6))
