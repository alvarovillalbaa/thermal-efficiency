from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import unittest

from residuals import Point, candidates, corrections, score


PLAN = json.loads((Path(__file__).resolve().parents[1] / "protocol.json").read_bytes())


def point(hour, error=0, low=True):
    return Point(datetime(2015, 1, 1, tzinfo=timezone.utc) + timedelta(hours=hour), low, error)


class ResidualTests(unittest.TestCase):
    def test_release_and_window_boundaries_with_missing_issues(self):
        points = [point(0, 300), point(3), point(10), point(13)]
        key = ("latest24", "1")
        self.assertEqual(corrections(points, 12, 1, [key], PLAN)[key], [0, 0, 0, 300])
        self.assertEqual(corrections(points, 12, 4, [key], PLAN)[key], [0, 0, 0, 0])
        sparse = [point(0, 300), point(36), point(37)]
        self.assertEqual(corrections(sparse, 12, 1, [key], PLAN)[key], [0, 300, 0])

    def test_clip_before_gain_and_round_half_to_even(self):
        points = [point(0, 999_000), point(2, 5), point(4, -7), point(6)]
        key = ("latest24", "1/2")
        self.assertEqual(corrections(points, 1, 1, [key], PLAN)[key], [0, 125_000, 2, -4])

    def test_regime_and_pooled_support(self):
        points = [point(i, 100, i >= 12) for i in range(24)]
        points[:12] = [point(i, -100, False) for i in range(12)]
        points.extend((point(25, 0, True), point(26, 0, False)))
        key = ("regime168", "1")
        values = corrections(points, 1, 1, [key], PLAN)[key]
        self.assertEqual(values[8], 0)
        self.assertEqual(values[9], -100)
        self.assertEqual(values[23], -100)
        self.assertEqual(values[-2:], [100, -100])

    def test_zero_policy_and_paired_score(self):
        points = [point(0, 20), point(25, -30)]
        keys = candidates(PLAN)
        self.assertEqual(keys[0], ("uncorrected", "0"))
        self.assertEqual(len(keys), 9)
        zero = corrections(points, 1, 1, keys, PLAN)[keys[0]]
        self.assertEqual(score(points, zero)["paired_utc_days"], {"wins": 0, "losses": 0, "ties": 2})
        self.assertEqual(score(points, [10, 10])["paired_utc_days"], {"wins": 1, "losses": 1, "ties": 0})

    def test_reject_duplicate_and_noncausal_issues(self):
        with self.assertRaises(ValueError):
            corrections([point(0), point(0)], 1, 1, candidates(PLAN), PLAN)
        with self.assertRaises(ValueError):
            corrections([point(0)], 0, 0, candidates(PLAN), PLAN)
