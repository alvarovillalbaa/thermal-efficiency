from collections import namedtuple
from datetime import datetime, timezone
from fractions import Fraction as Q
import unittest

from latency import FEATURES, HOUR, admitted, check_fit, observation, paired_days


Edge = namedtuple("Edge", "room outdoor power duct target")
AT = datetime(2014, 1, 1, tzinfo=timezone.utc)
PATH = tuple(Edge(i, i + 10, i + 20, i + 30, i + 1) for i in range(5))


class LatencyTests(unittest.TestCase):
    def test_stale_room_with_separate_driver_age(self):
        room, features = observation(AT, PATH, 3, 2, 2, 0)
        self.assertEqual(room, 0)
        self.assertEqual(tuple(features.values()), (12, 22, 32))
        self.assertEqual(tuple(observation(AT, PATH, 3, 2, 2, 2)[1].values()), (10, 20, 30))

    def test_future_edges_cannot_affect_features(self):
        change = PATH[:3] + (Edge(99, 99, 99, 99, 99),) * 2
        self.assertEqual(observation(AT, PATH, 3, 2, 1, 0), observation(AT, change, 3, 2, 1, 0))

    def test_oldest_record_must_be_inside_same_partition(self):
        stamps = [AT + i * HOUR for i in range(8)]
        rows, _, _ = admitted(stamps, dict.fromkeys(stamps, PATH[0]), (AT, AT + 3 * HOUR, AT + 8 * HOUR), 2, 1)
        self.assertEqual([x for x, _ in rows["test"]], stamps[5:7])
        self.assertEqual(rows["train"], [])

    def test_one_sided_fit_certificate(self):
        samples = [(dict.fromkeys(FEATURES, 0) | {FEATURES[0]: x}, -x) for x in (-1, 1)]
        card = {"intercept_K": Q(0), "coefficients": dict.fromkeys(FEATURES, Q(0))}
        check_fit(samples, card)
        with self.assertRaises(ValueError):
            check_fit([(x, -y) for x, y in samples], card)

    def test_day_aggregation_keeps_ties_and_day_denominators(self):
        result = paired_days(list(map(Q, [1, 3, 1])), list(map(Q, [2, 2, 2])), ["a", "a", "b"])
        self.assertEqual((result["utc_days"], result["wins"], result["ties"]), (2, 1, 1))
