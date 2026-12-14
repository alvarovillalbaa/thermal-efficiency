from collections import namedtuple
from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q
import unittest

from drivers import CHANNELS, Drivers, Profile, audit_decay, fit_decay, history_forecast, profiles
from observations import HOUR, Window
from run import check_endpoint, closed_form, forcing_cases

Edge = namedtuple("Edge", "outdoor power duct")
ORIGIN = datetime(2014, 1, 10, tzinfo=timezone.utc)


class ForcingTests(unittest.TestCase):
    def test_same_clock_history_and_empty_fallback(self):
        first = Drivers(Q(8), Q(2), Q(-4))
        expected = Drivers(Q(6), Q(3), Q(2))
        sources = {ORIGIN + HOUR - timedelta(days=1): Drivers(Q(4), Q(1), Q(0)),
                   ORIGIN + HOUR - timedelta(days=2): Drivers(Q(8), Q(5), Q(4))}
        saved = profiles(sources, [ORIGIN + HOUR, ORIGIN + 2 * HOUR], 7)
        data, availability = history_forecast(ORIGIN, first, 3, saved)
        self.assertEqual(data, [first, expected, first])
        self.assertEqual(availability, [ORIGIN - 22 * HOUR, None])

    def test_availability_refuses_unfinished_historical_edge(self):
        first = Drivers(Q(0), Q(0), Q(0))
        profile = {ORIGIN + HOUR: Profile(first, ORIGIN + HOUR, 1)}
        with self.assertRaises(ValueError):
            history_forecast(ORIGIN, first, 2, profile)

    def test_exact_grid_fit_and_audit(self):
        zero = Drivers(Q(0), Q(0), Q(0))
        grid = (Q(0), Q(1, 2), Q(1))
        window = Window(ORIGIN, "all_low", (Edge(Q(10), Q(2), Q(4)), Edge(Q(5), Q(1), Q(2))))
        past = {ORIGIN + HOUR: Profile(zero, ORIGIN - 22 * HOUR, 1)}
        fit = fit_decay([window], past, grid, 2)
        self.assertEqual([fit[k]["rho"] for k in CHANNELS], [Q(1, 2)] * 3)
        audit_decay([window], past, grid, fit, 2)

    def test_ablation_channels_and_closed_form(self):
        current, later = Drivers(Q(10), Q(2), Q(-2)), Drivers(Q(8), Q(3), Q(5))
        outcomes = forcing_cases(current, [current, later], [current, current], [(1, 1, 1), (0, 0, 0)])
        self.assertEqual(outcomes["measured_outdoor_only"][-1], Drivers(Q(8), Q(2), Q(-2)))
        self.assertEqual(outcomes["measured_hvac_only"][-1], Drivers(Q(10), Q(3), Q(5)))
        card = {"intercept_K": Q(0), "coefficients": {"external_gradient_K": Q(1, 2),
                "power_kW": Q(0), "supply_minus_return_K": Q(0)}}
        self.assertEqual(check_endpoint(Q(20), outcomes["measured_all"], closed_form(card, 2)), Q(23, 2))


if __name__ == "__main__":
    unittest.main()
