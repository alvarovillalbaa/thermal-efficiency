"""T2: invented physical fixtures and adversarial interface inputs."""

import copy
from dataclasses import asdict, replace
import math
import unittest

from thermal_efficiency import export_flexibility, validate_trajectory
from thermal_efficiency.fixtures import plant, scenario
from thermal_efficiency.model import EquipmentMap, ThermalPlant, ThermalScenario, simulate, validate_action, zone_step
from thermal_efficiency.surrogate import two_node_step


class PhysicsTests(unittest.TestCase):
    def test_exact_rc_solution_and_semigroup(self):
        whole = zone_step(20, 0, 1, 2, 5, .2, 1)
        analytical = 15+5*math.exp(-.04)
        self.assertAlmostEqual(whole, analytical)
        half = zone_step(20, 0, 1, 2, 5, .2, .5)
        self.assertAlmostEqual(whole, zone_step(half, 0, 1, 2, 5, .2, .5))

    def test_balance_all_crossed_arms(self):
        for use in ("heating", "cooling", "process"):
            for arch in ("reference", "recovery", "storage", "recovery-storage"):
                for controller in ("rule", "predictive"):
                    with self.subTest(use=use, arch=arch, controller=controller):
                        r = simulate(plant(arch), scenario(use), controller)
                        self.assertEqual(r["status"], "feasible")
                        self.assertEqual(r["metrics"]["fallback_intervals"], 0)
                        self.assertLess(r["metrics"]["maximum_normalized_balance_residual"], .001)
                        for t in r["trace"]:
                            self.assertAlmostEqual(t["electrical_kw"], t["compressor_heating_kw"]+t["compressor_cooling_kw"]+t["backup_kw"]+t["auxiliary_kw"])
                            self.assertAlmostEqual(t["zone_delta_kwh"], t["envelope_exchange_kwh"]+(t["internal_kw"]+t["useful_heating_kw"]-t["useful_cooling_kw"])*t["dt_h"] if use != "process" else 0.)

    def test_recovery_not_double_counted(self):
        r = simulate(plant("recovery"), scenario("process"))
        for t in r["trace"]:
            self.assertLessEqual(t["recovered_heat_kw"], t["useful_cooling_kw"]+t["compressor_cooling_kw"]+1e-9)
        self.assertGreater(r["metrics"]["recovered_kwh"], 0)

    def test_ratio_of_integrated_energies(self):
        r = simulate(plant(), scenario("heating"))
        self.assertAlmostEqual(r["metrics"]["seasonal_heating_cop"], r["metrics"]["heating_kwh"]/r["metrics"]["electrical_kwh"])
        self.assertGreater(r["metrics"]["auxiliary_kwh"], 0)

    def test_bounds_reject_without_extrapolation(self):
        for x, y in ((-11, 35), (10, 61), (float("nan"), 35)):
            with self.assertRaises(ValueError):
                EquipmentMap().evaluate(x, y)

    def test_bilinear_known_value(self):
        m = EquipmentMap()
        self.assertAlmostEqual(m.evaluate(0, 47.5), (2.4+1.8+3.4+2.4)/4)

    def test_map_fault_rejects_and_retains_failed_service(self):
        s = scenario("heating")
        rows = [dict(r, outdoor_c=-40., forecast_outdoor_c=-40.) for r in s.intervals]
        r = simulate(plant(), replace(s, intervals=tuple(rows)))
        self.assertEqual(r["status"], "infeasible")
        self.assertEqual(r["metrics"]["fallback_intervals"], len(rows))
        self.assertGreater(r["metrics"]["shortfall_kwh"], 0)

    def test_stale_and_over_capacity_actions(self):
        p, s = plant(), scenario()
        action = simulate(p, s)["trace"][0]["action"]
        for key, value in (("observation_id", "stale"), ("heat_kw", 100.), ("backup_kw", 100.), ("flow_kg_s", 100.), ("supply_c", 100.)):
            with self.assertRaises(ValueError):
                validate_action(p, s, s.intervals[0], dict(action, **{key: value}), 0)

    def test_storage_energy_cannot_be_created(self):
        p, s = plant("storage"), scenario()
        a = simulate(p, s)["trace"][0]["action"]
        for change in ({"charge_kw": 1., "discharge_kw": 1.}, {"charge_kw": 0., "discharge_kw": 1.}):
            with self.assertRaises(ValueError):
                validate_action(p, s, s.intervals[0], dict(a, **change), 0)

    def test_initial_terminal_energy_must_match(self):
        s = replace(scenario(), initial_store_kwh=7.)
        with self.assertRaises(ValueError):
            simulate(plant("storage"), s)

    def test_invalid_chronology_and_forecast(self):
        s = asdict(scenario())
        for key, value in (("start_utc", s["intervals"][0]["end_utc"]), ("forecast_issued_utc", "2030-01-01T00:00:00Z")):
            d = copy.deepcopy(s)
            d["intervals"][0][key] = value
            with self.assertRaises(ValueError):
                ThermalScenario.from_record(d)

    def test_unknown_version_and_nonfinite_inputs(self):
        with self.assertRaises(ValueError):
            replace(scenario(), schema_version="latest")
        with self.assertRaises(ValueError):
            ThermalPlant(rated_kw=float("inf"))
        with self.assertRaises(ValueError):
            replace(scenario(), units={"power": "W"})

    def test_predictive_failure_is_retained(self):
        r = simulate(plant("storage"), scenario("process", fault="demand_spike"), "predictive")
        self.assertTrue(r["metrics"]["planning_fallback"])
        self.assertEqual(r["status"], "infeasible")

    def test_delay_bias_spike_retained(self):
        for fault in ("sensor_bias", "demand_spike"):
            r = simulate(plant(), scenario("process" if fault == "demand_spike" else "heating", fault=fault))
            self.assertEqual(r["status"], "infeasible")
            self.assertGreater(r["metrics"]["shortfall_kwh"]+r["metrics"]["comfort_kh"], 0)
        delayed = simulate(plant(), scenario("heating", fault="actuator_delay"))
        self.assertGreater(delayed["metrics"]["backup_kwh"], 0)
        self.assertEqual(delayed["trace"][0]["compressor_heating_kw"], 0.)

    def test_trajectory_witness_and_tampering(self):
        for use in ("heating", "cooling", "process"):
            state = {"plant": asdict(plant("recovery-storage")), "scenario": asdict(scenario(use))}
            e = export_flexibility(state, len(state["scenario"]["intervals"]))
            checked = validate_trajectory(e, e["witness_actions"])
            self.assertTrue(checked["valid"])
            for a, b in zip(checked["electrical_kw"], e["witness_electrical_kw"]):
                self.assertAlmostEqual(a, b)
            with self.assertRaises(ValueError):
                validate_trajectory(e, e["witness_actions"][:-1])
            changed = copy.deepcopy(e)
            changed["model"]["plant"]["storage_kwh"] = 100
            with self.assertRaises(ValueError):
                validate_trajectory(changed, e["witness_actions"])

    def test_individual_bounds_do_not_imply_trajectory_feasible(self):
        state = {"plant": asdict(plant("storage")), "scenario": asdict(scenario())}
        e = export_flexibility(state, 24)
        a = copy.deepcopy(e["witness_actions"])
        a[0]["charge_kw"], a[0]["discharge_kw"] = 0., 1.
        with self.assertRaises(ValueError):
            validate_trajectory(e, a)

    def test_two_node_step_convergence(self):
        a = two_node_step(20, 20, 0, 4, 1, 120)
        b = two_node_step(20, 20, 0, 4, 1, 240)
        self.assertLess(max(abs(x-y) for x, y in zip(a, b)), .001)


if __name__ == "__main__":
    unittest.main()
