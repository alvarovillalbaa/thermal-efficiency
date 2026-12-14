from copy import deepcopy
import json
import unittest
from unittest.mock import patch
from pathlib import Path
import producer

from producer import HERE,inputs,produce,digest,original_binding


class ProducerTests(unittest.TestCase):
    def probe(self):
        p=json.loads((HERE/"protocol.json").read_text())
        p.update(hours=2,event_start_hour=0,event_end_hour=1,cases=[{"scenario_id":"development-flat","mean_outdoor_c":5.}])
        p["forcing"]["daily_outdoor_amplitude_c"]=0.
        return p

    def test_declared_forcing_without_simulation(self):
        p=self.probe();plant,scenario=inputs(p,p["cases"][0])
        self.assertEqual(plant.storage_kwh,6.)
        self.assertEqual(len(scenario.intervals),2)
        self.assertTrue(all(r["outdoor_c"]==r["forecast_outdoor_c"]==5. for r in scenario.intervals))
        self.assertTrue(all(r["forecast_issued_utc"]==p["start_utc"] for r in scenario.intervals))

    def test_exact_original_responses_and_opaque_physical_identity(self):
        p=self.probe();result=produce(p)
        self.assertEqual(result["artifact_id"],digest({k:v for k,v in result.items() if k!="artifact_id"}))
        case=result["cases"][0]
        self.assertEqual(case["physical_asset_id"],p["physical_asset_id"])
        self.assertNotEqual(case["physical_asset_id"],case["scenario_id"])
        for program in case["programs"][:2]:
            self.assertEqual(program["actions"],[r["action"] for r in program["reference_response"]["trace"]])
            self.assertNotIn("computation_s",program["reference_response"])
        self.assertIn("src/thermal_efficiency/model.py",original_binding())

    def test_pointwise_diagnostic_retains_commands_without_feasibility_label(self):
        result=produce(self.probe());program=result["cases"][0]["programs"][-1]
        self.assertEqual(program["role"],"registered-invalid-control-diagnostic")
        self.assertIsNone(program["reference_response"])
        self.assertEqual(program["actions"][0]["heat_kw"],0.)

    def test_loaded_source_and_original_freeze_drift_refuse(self):
        read=Path.read_bytes;target=Path(producer.__file__).resolve()
        def changed(path):return b"edited after import" if path.resolve()==target else read(path)
        with patch.object(Path,"read_bytes",changed),self.assertRaises(ValueError):produce(self.probe())
        with patch.object(producer,"ORIGINAL_FREEZE_SHA256","0"*64),self.assertRaises(ValueError):produce(self.probe())


if __name__=="__main__":unittest.main()
