from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cadence import HOUR, POLICIES, aggregate, choose, origins, phase_scores, reading


class CadenceTests(unittest.TestCase):
    def setUp(self):
        self.now = datetime(2020, 2, 1, tzinfo=timezone.utc)

    def test_screen_rejects_only_the_affected_channel_at_the_issued_label(self):
        samples = {self.now: (Q(22), Q(23)), self.now - HOUR: (Q(21), None)}
        self.assertEqual(reading(samples, self.now, HOUR, (10, 40), 0), (21_000_000, "valid"))
        self.assertEqual(reading(samples, self.now, HOUR, (10, 40), 1), (None, "missing_reading"))

    def test_gap_is_rebased_and_falls_back_only_without_paired_reading(self):
        self.assertEqual(choose(0, 25, None, 23, 24, (10, 40), False), (23, "timely"))
        self.assertEqual(choose(2, 25, 20, 24, 26, (10, 40), True), (29, "cached_gap"))
        self.assertEqual(choose(2, 25, None, 24, 26, (10, 40), True), (26, "drivers"))
        self.assertEqual(choose(2, 25, 20, 24, 26, (10, 40), False), (26, "drivers"))

    def test_air_cohort_requires_previous_and_target_support(self):
        tape = {self.now + i * HOUR: SimpleNamespace(target=(i,)) for i in (0, 1, 2, 4, 5)}
        self.assertEqual(list(origins(tape, 2, [2])), [(tape[self.now + HOUR], (2,))])

    def test_phase_changes_only_the_current_poll_and_previous_slot(self):
        rows = [(SimpleNamespace(issue=self.now + i * HOUR), None) for i in range(2)]
        choices = [{0: (i, "timely"), 1: (10 + i, "cached_gap")} for i in range(2)]
        simple = lambda errors: sum(errors)
        report = phase_scores(rows, {"always_drivers": [100, 101]}, choices, [2], simple)["2"]
        self.assertEqual([v[POLICIES[0]]["air"] for v in report.values()], [11, 11])
        self.assertEqual([v[POLICIES[1]]["air"] for v in report.values()], [101, 101])
        self.assertEqual([v["scheduled_issues"] for v in report.values()], [1, 1])

    def test_one_failing_phase_disqualifies_the_cadence(self):
        def air(a, b):
            return {"MAE_K": Q(a), "p95_K": Q(b)}

        def phase(a, b):
            return {k: {"air": air(a, b)} for k in POLICIES}

        group = {"controls": {"hourly": air(0, 0), "always_drivers": air("0.1", "0.2")},
                 "cadences": {"1": {"0": phase(0, 0)}, "2": {"0": phase(0, 0), "1": phase("0.001", "0.021")}}}
        series = {"year1": {"1": {"rooms": {"r": group}}}}
        outcome = aggregate(series, [1, 2], ["0.010", "0.020"])["1"]
        self.assertTrue(all(row["longest_passing_hours"] == 1 for row in outcome.values()))
