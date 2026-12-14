"""T2: independent Euler trajectories and malformed grouped holdouts."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import math
import unittest

from surrogate_v2 import evaluate_surrogate, fit_surrogate


def trajectory(group, start, length=8):
    temperature = 20.
    rows = []
    for index in range(length):
        outdoor, heat = 5.+index, float(index % 3)
        following = temperature+.04*(outdoor-temperature)+.2*heat
        rows.append({"group": group, "start_utc": (start+timedelta(hours=index)).isoformat(),
                     "end_utc": (start+timedelta(hours=index+1)).isoformat(), "dt_h": 1.,
                     "temperature_c": temperature, "next_temperature_c": following,
                     "outdoor_c": outdoor, "net_heat_kw": heat})
        temperature = following
    return rows


def inputs():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    train = trajectory("train", start)
    holdout = trajectory("cold", start.replace(month=3))+trajectory("hot", start.replace(month=4))
    protocol = {"protocol_id": "T2-identifiable-Euler", "calibration_groups": ["train"],
                "holdout_groups": ["cold", "hot"], "calibration_end_utc": "2026-02-01T00:00:00Z",
                "domain": {"outdoor_min_c": -20, "outdoor_max_c": 45,
                           "heat_min_kw": -20, "heat_max_kw": 20, "max_dt_h": 1},
                "source_ids": ["invented-exact-Euler"],
                "thresholds": {"one_step_rmse_c": .1, "rollout_max_error_c": .5,
                               "heat_equivalent_mae_kw": .8}}
    return train, holdout, protocol


class ChronologicalTests(unittest.TestCase):
    def test_independent_coefficients_and_complete_rollout(self):
        train, held, protocol = inputs()
        model = fit_surrogate(train, protocol)
        self.assertAlmostEqual(model["a_per_h"], .04)
        self.assertAlmostEqual(model["b_k_kwh"], .2)
        result = evaluate_surrogate(model, held)
        self.assertLess(result["rollout_max_error_c"], 1e-12)
        self.assertTrue(result["passes_registered_tolerances"])
        self.assertEqual(result["control_authority"], "none")
        self.assertEqual(result["group_count"], 2)
        self.assertEqual(result["fitted_model_sha256"], model["fitted_model_sha256"])
        self.assertEqual(result["calibration_data_sha256"], model["calibration_data_sha256"])

    def test_unknown_and_missing_groups_rejected(self):
        train, held, protocol = inputs()
        model = fit_surrogate(train, protocol)
        bad = deepcopy(held)
        bad[0]["group"] = "unregistered"
        for rows in (bad, held[:8], []):
            with self.subTest(rows=len(rows)), self.assertRaises(ValueError):
                evaluate_surrogate(model, rows)

    def test_reordering_duplicates_gaps_overlaps_and_state_resets_rejected(self):
        train, held, protocol = inputs()
        model = fit_surrogate(train, protocol)
        variants = [held[1:2]+held[:1]+held[2:], held[:1]+held, held[:1]+held[2:]]
        for change in ({"start_utc": held[0]["start_utc"]}, {"temperature_c": 20.}):
            bad = deepcopy(held)
            bad[1].update(change)
            variants.append(bad)
        for rows in variants:
            with self.subTest(rows=rows[:2]), self.assertRaises(ValueError):
                evaluate_surrogate(model, rows)

    def test_interleaving_independent_groups_preserves_metrics(self):
        train, held, protocol = inputs()
        model = fit_surrogate(train, protocol)
        interleaved = [row for pair in zip(held[:8], held[8:]) for row in pair]
        a, b = evaluate_surrogate(model, held), evaluate_surrogate(model, interleaved)
        for name in ("one_step_rmse_c", "rollout_max_error_c", "heat_equivalent_mae_kw"):
            self.assertAlmostEqual(a[name], b[name])
        self.assertNotEqual(a["holdout_data_sha256"], b["holdout_data_sha256"])

    def test_numeric_time_domain_and_missing_fields_rejected(self):
        train, held, protocol = inputs()
        model = fit_surrogate(train, protocol)
        changes = [{"dt_h": 0.5}, {"end_utc": held[0]["start_utc"]},
                   {"start_utc": "2026-03-01T00:00:00"}, {"start_utc": None},
                   {"next_temperature_c": math.nan}, {"temperature_c": math.inf},
                   {"net_heat_kw": True}, {"outdoor_c": 46.}, {"dt_h": -1.}]
        for change in changes:
            bad = deepcopy(held)
            bad[0].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                evaluate_surrogate(model, bad)
        bad = deepcopy(held)
        del bad[0]["end_utc"]
        with self.assertRaises(ValueError):
            evaluate_surrogate(model, bad)

    def test_cutoff_and_group_rules_also_apply_to_calibration(self):
        train, held, protocol = inputs()
        for change in ({"group": "cold"}, {"next_temperature_c": math.nan}):
            bad = deepcopy(train)
            bad[0].update(change)
            with self.assertRaises(ValueError):
                fit_surrogate(bad, protocol)
        bad = deepcopy(train)
        bad.reverse()
        with self.assertRaises(ValueError):
            fit_surrogate(bad, protocol)
        for key, value in (("holdout_groups", ["train"]), ("holdout_groups", ["cold", "cold"])):
            bad_protocol = deepcopy(protocol)
            bad_protocol[key] = value
            with self.assertRaises(ValueError):
                fit_surrogate(train, bad_protocol)

    def test_model_copies_registered_thresholds(self):
        train, held, protocol = inputs()
        model = fit_surrogate(train, protocol)
        protocol["thresholds"]["one_step_rmse_c"] = math.nan
        self.assertTrue(evaluate_surrogate(model, held)["passes_registered_tolerances"])
        model["b_k_kwh"] = 0
        with self.assertRaises(ValueError):
            evaluate_surrogate(model, held)

    def test_legacy_models_require_refit_and_failed_tolerance_is_retained(self):
        train, held, protocol = inputs()
        model = fit_surrogate(train, protocol)
        model["schema_version"] = "0.1.0"
        with self.assertRaises(ValueError):
            evaluate_surrogate(model, held)
        model["schema_version"] = "0.2.1"
        # Change a complete trajectory consistently; preserve continuity.
        for row in held[:8]:
            row["temperature_c"] += 10
            row["next_temperature_c"] += 10
        self.assertFalse(evaluate_surrogate(model, held)["passes_registered_tolerances"])

    def test_protocol_and_coefficient_changes_cannot_keep_old_provenance(self):
        train, held, protocol = inputs()
        original = fit_surrogate(train, protocol)
        changes = [lambda m: m["thresholds"].update(rollout_max_error_c=1e12),
                   lambda m: m["domain"].update(heat_max_kw=100),
                   lambda m: m["holdout_groups"].append("extra"),
                   lambda m: m.update(a_per_h=m["a_per_h"]*2),
                   lambda m: m["registered_protocol"].update(protocol_id="changed"),
                   lambda m: m.update(protocol_sha256="0"*64)]
        for change in changes:
            model = deepcopy(original)
            change(model)
            with self.subTest(model=model), self.assertRaises(ValueError):
                evaluate_surrogate(model, held)


if __name__ == "__main__":
    unittest.main()
