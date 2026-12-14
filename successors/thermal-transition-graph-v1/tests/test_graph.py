from copy import deepcopy
from decimal import Decimal, localcontext
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import thermal_graph as model
from thermal_efficiency.model import ThermalPlant, ThermalScenario


def flat_fixture(outside=5., internal=1., **plant_options):
    row = {"start_utc": "2026-01-01T00:00:00Z", "end_utc": "2026-01-01T01:00:00Z",
           "forecast_issued_utc": "2026-01-01T00:00:00Z", "outdoor_c": outside,
           "forecast_outdoor_c": outside, "internal_kw": internal, "heat_kw": 0., "cool_kw": 0.,
           "price_eur_kwh": .22, "emissions_kg_kwh": .2, "occupied": True}
    plant = ThermalPlant(storage_kwh=6., **plant_options)
    scenario = ThermalScenario(scenario_id="T2-flat-analytic-development", use_case="heating",
                               intervals=(row,), supply_c=35., return_c=30.,
                               source_ids=("authored-analytic-one-hour-not-registered-study",))
    return plant, scenario, row


class GraphTests(unittest.TestCase):
    def test_no_store_uniform_analytic_heat_cop_electric_and_rc(self):
        plant, scenario, row = flat_fixture()
        edge = model.transition(plant, scenario, row, 0, 0)
        self.assertTrue(edge["valid"])
        self.assertAlmostEqual(edge["useful_heating_kw"], .2 * (20 - 5) - 1)
        self.assertAlmostEqual(edge["electrical_kw"], 2 / 3.15 + .22)
        self.assertAlmostEqual(edge["action"]["flow_kg_s"], 2 / (4.18 * 5))
        self.assertAlmostEqual(edge["envelope_exchange_kwh"], -.2 * (20 - 5))
        self.assertAlmostEqual(edge["temperature_after_c"], 20.)
        self.assertIsNone(edge["original_validation_error"])

    def test_same_positive_stock_requires_loss_replenishment(self):
        plant, scenario, row = flat_fixture()
        edge = model.transition(plant, scenario, row, 4, 4)
        self.assertTrue(edge["valid"])
        self.assertAlmostEqual(edge["action"]["charge_kw"], .04 / .95)
        self.assertEqual(edge["action"]["discharge_kw"], 0.)
        self.assertAlmostEqual(edge["loss_kwh"], .04 + (.04 / .95) * .05)
        self.assertGreater(edge["electrical_kw"], 2 / 3.15 + .22)
        self.assertAlmostEqual(edge["store_after_kwh"], 4.)

    def test_negative_required_production_retains_overdelivery_refusal(self):
        plant, scenario, row = flat_fixture()
        edge = model.transition(plant, scenario, row, 4, 1)
        self.assertFalse(edge["valid"])
        self.assertEqual(edge["rejections"], ["negative_production", "fixed_useful_service", "fixed_temperature"])
        self.assertAlmostEqual(edge["action"]["discharge_kw"], (4 * .99 - 1) * .95)
        self.assertLess(edge["required_production_kw"], 0.)
        self.assertGreater(edge["useful_heating_kw"], 2.)
        self.assertGreater(edge["temperature_after_c"], 20.)
        self.assertIsNone(edge["original_validation_error"])

    def test_power_violation_is_retained_without_clipping(self):
        plant, scenario, row = flat_fixture()
        edge = model.transition(plant, scenario, row, 0, 6)
        self.assertFalse(edge["valid"])
        self.assertEqual(edge["rejections"], ["original_action_invalid"])
        self.assertEqual(edge["original_validation_error"], "storage power")
        self.assertAlmostEqual(edge["action"]["charge_kw"], 6 / .95)
        self.assertGreater(edge["action"]["charge_kw"], plant.storage_power_kw)
        self.assertAlmostEqual(edge["store_after_kwh"], 6.)

    def test_hp_backup_and_auxiliary_switching_match_original_boundary(self):
        plant, scenario, row = flat_fixture(rated_kw=1.)
        edge = model.transition(plant, scenario, row, 0, 0)
        self.assertTrue(edge["valid"])
        self.assertAlmostEqual(edge["action"]["heat_kw"], 1.)
        self.assertAlmostEqual(edge["action"]["backup_kw"], 1.)
        self.assertAlmostEqual(edge["electrical_kw"], 1 / 3.15 + 1 + .22)
        plant, scenario, row = flat_fixture(outside=20., internal=0.)
        idle = model.transition(plant, scenario, row, 0, 0)
        holding = model.transition(plant, scenario, row, 4, 4)
        self.assertTrue(idle["valid"] and holding["valid"])
        self.assertEqual(idle["electrical_kw"], .02)
        self.assertEqual(idle["auxiliary_kw"], .02)
        self.assertEqual(holding["auxiliary_kw"], .22)

    def test_independent_decimal_store_and_thermal_balance(self):
        plant, scenario, row = flat_fixture()
        edge = model.transition(plant, scenario, row, 1, 3)
        self.assertTrue(edge["valid"])
        with localcontext() as context:
            context.prec = 40
            d = lambda value: Decimal(str(value))
            charge, discharge = edge["action"]["charge_kw"], edge["action"]["discharge_kw"]
            expected_store = Decimal(".99") + Decimal(".95") * d(charge) - d(discharge) / Decimal(".95")
            loss = Decimal(".01") + Decimal(".05") * d(charge) + (1 / Decimal(".95") - 1) * d(discharge)
            boundary = d(edge["compressor_electrical_kw"]) + d(edge["ambient_heat_absorbed_kw"]) - d(edge["useful_heating_kw"])
            self.assertLess(abs(expected_store - d(edge["store_after_kwh"])), Decimal("1e-14"))
            self.assertLess(abs(boundary - (expected_store - 1 + loss)), Decimal("1e-14"))

    def test_all49_attempts_are_ordered_and_identity_bound(self):
        plant, scenario, _ = flat_fixture()
        hour = model.hour_record(plant, scenario, 0)
        self.assertEqual(len(hour["edges"]), 49)
        self.assertEqual([(e["source_state"], e["target_state"]) for e in hour["edges"]],
                         [(a, b) for a in range(7) for b in range(7)])
        self.assertEqual(len({e["edge_id"] for e in hour["edges"]}), 49)
        self.assertTrue(any(e["valid"] for e in hour["edges"]))
        self.assertTrue(any(not e["valid"] for e in hour["edges"]))
        for edge in hour["edges"]:
            self.assertEqual(edge["edge_id"], model.digest({k: v for k, v in edge.items() if k != "edge_id"}))
            self.assertEqual(edge["action"]["observation_id"], hour["start_utc"])

    def test_state_and_physical_scope_refusals(self):
        plant, scenario, row = flat_fixture()
        for value in (-1, 7, True, 1., "1"):
            with self.assertRaises(ValueError):
                model.transition(plant, scenario, row, value, 0)
        half_hour = deepcopy(row)
        half_hour["end_utc"] = "2026-01-01T00:30:00Z"
        with self.assertRaisesRegex(ValueError, "one-hour"):
            model.transition(plant, scenario, half_hour, 0, 0)

    def test_source_binding_and_first_capture_cli_gate(self):
        binding = model.source_binding()
        self.assertEqual(len(binding["original"]), 7)
        self.assertEqual(model.reference_exchange()["protocol_sha256"], model.REFERENCE_PROTOCOL_SHA256)
        read = Path.read_bytes
        target = Path(model.__file__).resolve()
        with patch.object(Path, "read_bytes", lambda path: b"changed" if path.resolve() == target else read(path)):
            with self.assertRaisesRegex(ValueError, "loaded thermal graph source changed"):
                model.source_binding()
        with tempfile.TemporaryDirectory(prefix="thermal-graph-gate-") as directory:
            out = Path(directory) / "graph.json"
            with patch.object(model, "HERE", Path(directory) / "unreviewed"), \
                    patch("sys.argv", ["thermal_graph.py", "--out", str(out)]):
                with self.assertRaisesRegex(ValueError, "review and freeze"):
                    model.main()
            self.assertFalse(out.exists())


if __name__ == "__main__":
    unittest.main()
