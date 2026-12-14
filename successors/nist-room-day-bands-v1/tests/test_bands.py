from datetime import date
from fractions import Fraction as Q
import unittest

from bands import Group, calibrate, complete_days, decision, order_statistic, score


class BandTests(unittest.TestCase):
    def test_order_statistic_rejects_unattainable_rank_and_handles_ties(self):
        value, record = order_statistic([Q(1)] * 9 + [Q(2)], Q(9, 10))
        self.assertEqual(record["rank"], 10)
        self.assertEqual(value, 2)
        with self.assertRaises(ValueError):
            order_statistic([1, 2], Q(9, 10))

    def test_requires_every_hour_for_every_group(self):
        complete = {i: i for i in range(24)}
        chosen, counts = complete_days({
            "first": {"2014-02-01": complete, "2014-02-02": complete},
            "other": {"2014-02-01": complete, "2014-02-02": {i: i for i in range(23)}},
        }, date(2014, 2, 1), date(2014, 2, 4))
        self.assertEqual(list(chosen), ["2014-02-01"])
        self.assertEqual(counts, {"complete_days": 1, "partial_days": 1, "days_without_endpoints": 1,
                                  "calendar_days": 3, "excluded_endpoints": 47})

    def test_joint_multiplier_accounts_for_both_leads(self):
        a, b = Group("living", 1), Group("living", 12)
        neutral = {"some": Q(1)}
        high = {"some": Q(3)}
        first = {"some": Q(2)}
        samples = {i: {a: (neutral, first if i == 0 else neutral),
                       b: (neutral, high if i == 1 else neutral)} for i in range(4)}
        widths, _, _ = calibrate(samples, (a, b), (1, 12), Q(3, 5), Q(1, 100), "some")
        self.assertEqual(widths["marginal"], {a: Q(1), b: Q(1)})
        self.assertEqual(widths["per_lead_day"], {a: Q(1), b: Q(1)})
        self.assertEqual(widths["joint_day"], {a: Q(2), b: Q(2)})

    def test_closed_band_and_excursion_count(self):
        self.assertEqual(decision(Q(1, 4), Q(1, 4), Q(1, 2)), "inside")
        self.assertEqual(decision(Q(3, 4), Q(1, 4), Q(1, 2)), "abstain")
        self.assertEqual(decision(Q(-1), Q(1, 4), Q(1, 2)), "outside")
        g = Group("living", 1)
        observations = {"t": {g: ({"persistence": Q(-1), "model": Q(-1)},)}}
        stats = score(observations, {"t": {g: Q(1)}}, {g: Q(1, 4)}, (g,), (1,), Q(1, 2), "model")
        self.assertEqual(stats["joint_covered_days"], 0)
        self.assertEqual(stats["groups"][g.name]["missed_excursions"], 1)
