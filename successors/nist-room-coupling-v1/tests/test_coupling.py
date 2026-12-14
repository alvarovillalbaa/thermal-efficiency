from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

from coupling import Pair, fit, predict, stats


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "nist-hvac-forecast-v1"))
from regression import solve
sys.path.pop(0)


def trace():
    ratio, exchange = Q(2), Q(1, 5)
    slopes = (Q(".1"), Q(".2"), Q(".02"), Q(".01"), Q("-.1"), Q(".25"), Q("-.02"), Q("-.01"))
    origin = datetime(2013, 8, 1, tzinfo=timezone.utc)
    rows = []
    for a, b, out, power, duct in ((20, 21, 11, 0, 0), (20, 19, 14, 1, 1), (21, 20, 30, 2, 4),
                                  (22, 19, 13, 1, -2), (19, 19, 22, 0, -1), (24, 22, 17, 3, 0),
                                  (23, 21, 15, 2, 1)):
        change_a = slopes[0] + slopes[1] * (out - a) + slopes[2] * power + slopes[3] * duct
        change_b = slopes[4] + slopes[5] * (out - b) + slopes[6] * power + slopes[7] * duct
        rows.append(Pair(origin, (a, b), (out, power, duct),
                         (a + change_a + exchange * (b - a), b + change_b + exchange * (a - b) / ratio)))
    return ratio, (*slopes, exchange), rows


def moments(exterior, exchange):
    matrix = [[Q(i == j) for j in range(6)] for i in range(6)]
    matrix[1][5] = matrix[5][1] = Q(exterior)
    matrix[4][5] = matrix[5][4] = Q(exchange)
    return matrix


class CouplingTests(unittest.TestCase):
    def test_recover_reciprocal_update_at_unequal_capacity(self):
        ratio, exact, rows = trace()
        model = fit([stats(rows, i) for i in range(2)], ratio, solve)
        self.assertEqual(tuple(model["coefficients"]), exact)
        self.assertFalse(model["active_multipliers"])
        for row in rows:
            self.assertEqual(tuple(predict(row, i, ratio, model["coefficients"]) for i in range(2)), row.target)

    def test_negative_exchange_is_clamped_with_exact_zero_exchange_parity(self):
        stats = [moments(".2", "-.2"), moments(".25", "-.2")]
        passive = fit(stats, Q(1), solve)
        self.assertEqual(passive["active_multipliers"], {"exchange_nonnegative": Q(".4")})
        self.assertEqual(passive["coefficients"], [*fit(stats, None, solve)["coefficients"], 0])
        self.assertEqual(fit(stats, Q(1), solve, passive=False)["coefficients"][-1], Q("-.2"))

    def test_interior_exchange_with_active_convexity_face(self):
        stats = [moments(".8", ".6"), moments(".1", ".6")]
        passive = fit(stats, Q(1), solve)
        self.assertEqual(passive["active_multipliers"], {"living_self_weight_nonnegative": Q(4, 15)})
        self.assertEqual(passive["coefficients"][1], Q(8, 15))
        self.assertEqual(passive["coefficients"][-1], Q(7, 15))
        self.assertEqual(passive["coefficients"][1] + passive["coefficients"][-1], 1)
