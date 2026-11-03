"""T2: identifiable synthetic RC records; group/time and domain rejection."""

from datetime import datetime, timedelta, timezone
import unittest

from thermal_efficiency.surrogate import evaluate_surrogate, fit_surrogate, predict


def inputs():
    rows = []
    for i in range(12):
        start = datetime(2026, 1, 1, tzinfo=timezone.utc)+timedelta(hours=i)
        outdoor, t, q = float(i), 20., float(i % 4)
        rows.append({"group": "train", "start_utc": start.isoformat(),
                     "end_utc": (start+timedelta(hours=1)).isoformat(), "dt_h": 1.,
                     "outdoor_c": outdoor, "temperature_c": t, "net_heat_kw": q,
                     "next_temperature_c": t+.04*(outdoor-t)+.2*q})
    protocol = {"calibration_groups": ["train"], "holdout_groups": ["test"],
                "calibration_end_utc": "2026-02-01T00:00:00Z",
                "domain": {"outdoor_min_c": -20, "outdoor_max_c": 45, "heat_min_kw": -20, "heat_max_kw": 20, "max_dt_h": 1},
                "source_ids": ["invented-test"], "thresholds": {"one_step_rmse_c": .1, "rollout_max_error_c": .5, "heat_equivalent_mae_kw": .8}}
    return rows, protocol


class SurrogateTests(unittest.TestCase):
    def test_recovers_identifiable_rc(self):
        rows, protocol = inputs()
        m = fit_surrogate(rows, protocol)
        self.assertAlmostEqual(m["capacitance_kwh_k"], 5.)
        self.assertAlmostEqual(m["conductance_kw_k"], .2)

    def test_group_leakage_rejected(self):
        rows, protocol = inputs()
        protocol["holdout_groups"] = ["train"]
        with self.assertRaises(ValueError):
            fit_surrogate(rows, protocol)

    def test_future_and_unknown_groups_rejected(self):
        rows, protocol = inputs()
        for change in ({"group": "test"}, {"end_utc": "2027-01-01T00:00:00Z"}):
            bad = [dict(rows[0], **change)]+rows[1:]
            with self.assertRaises(ValueError):
                fit_surrogate(bad, protocol)

    def test_domain_and_nonidentifiable_data_rejected(self):
        rows, protocol = inputs()
        m = fit_surrogate(rows, protocol)
        with self.assertRaises(ValueError):
            predict(m, 20, 100, 1, 1)
        with self.assertRaises(ValueError):
            fit_surrogate([rows[0]]*10, protocol)

    def test_rejected_holdout_is_not_silently_accepted(self):
        rows, protocol = inputs()
        m = fit_surrogate(rows, protocol)
        held = [dict(r, group="test", start_utc="2026-03-01T00:00:00Z", end_utc="2026-03-01T01:00:00Z", next_temperature_c=30.) for r in rows]
        self.assertFalse(evaluate_surrogate(m, held)["accepted_for_control"])


if __name__ == "__main__":
    unittest.main()
