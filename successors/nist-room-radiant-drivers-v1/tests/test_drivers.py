from fractions import Fraction as Q
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest import TestCase

from audit_drivers import certificate
from gap_model import estimate, features, fit

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "nist-hvac-forecast-v1"))
try:
    from regression import solve
finally:
    sys.path.pop(0)


def samples(stale):
    return [((1, x, y), 3 + 2 * x + stale * y) for x in (-1, 1) for y in (-2, 2)]


class GapProxyTests(TestCase):
    def test_fit_reoptimizes_free_coefficients_at_each_stale_bound(self):
        for slope, bound in ((2, 1), (-1, 0)):
            rows = [((1, x, y + 4), target) for (one, x, y), target in samples(slope)]
            beta = fit(rows, solve, True)
            self.assertEqual(beta, [3 - 4 * bound, 2, bound])
            certificate(rows, beta, True)

    def test_unconstrained_and_interior_solutions_agree(self):
        rows = samples(Q(1, 2))
        self.assertEqual(fit(rows, solve), fit(rows, solve, True))
        self.assertEqual(fit(rows, solve), [3, 2, Q(1, 2)])

    def test_drivers_use_the_preceding_hour_and_retained_air_state(self):
        current = SimpleNamespace(start=(22, 24), drivers=(5, 130, -2), history=(20, 23))
        previous = SimpleNamespace(start=(21, 25))
        self.assertEqual(features(current, previous, 1), (10**6, -19, 130, -2, -1, -1))

    def test_proxy_rounds_before_clipping_and_keeps_endpoints(self):
        self.assertEqual(estimate(37, (3,), ((1,), 2), (10, 40)), (39, False))
        self.assertEqual(estimate(38, (5,), ((1,), 2), (10, 40)), (40, False))
        self.assertEqual(estimate(38, (7,), ((1,), 2), (10, 40)), (40, True))
