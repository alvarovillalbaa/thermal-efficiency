from datetime import datetime, timezone
from fractions import Fraction
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import compare, forecasts, summarize


class TransferTests(unittest.TestCase):
    def test_delayed_and_timely_inputs_use_only_registered_origins(self):
        label = datetime(2015, 2, 1, 12, tzinfo=timezone.utc)
        path = [
            SimpleNamespace(room=19, outdoor=4, power=3, duct=2),
            SimpleNamespace(room=20, outdoor=7, power=2, duct=1),
            SimpleNamespace(room=21, outdoor=9, power=1, duct=0),
            SimpleNamespace(room=700, outdoor=900, power=300, duct=200, target=22),
        ]
        coefficients = {"age_aware": 4, "timely_drivers": 5}
        parent = SimpleNamespace(
            convert=int,
            prediction=lambda coefficient, features: coefficient * features["power_kW"],
        )
        issue, errors = forecasts([(label, path)], 2, 2, 1, 3, coefficients, parent)[0]
        self.assertEqual(issue.hour, 13)
        self.assertEqual(errors, {"persistence": -2, "frozen_nominal": 4,
                                  "age_aware": 6, "timely_drivers": 3})

    def test_common_month_selection_and_exact_parent_parity(self):
        errors = {"persistence": Fraction(1), "frozen_nominal": Fraction(1, 2),
                  "age_aware": Fraction(2, 3), "timely_drivers": Fraction(1, 3)}
        rows = [(datetime(2015, m, 1, tzinfo=timezone.utc), errors) for m in (1, 2, 3)]
        prior = {arm: {k: str(v) for k, v in vals.items()}
                 for arm, vals in summarize(rows)["scores"].items()}
        result = compare({"year1": rows, "year2": rows}, [2, 3], prior)
        self.assertEqual(result["year2"]["common_months"]["issues"], 2)
        self.assertEqual(result["year2"]["common_months"]["paired_days_timely_vs_delayed_drivers"]["wins"], 2)
        prior["age_aware"]["MAE_K"] = "0"
        with self.assertRaisesRegex(ValueError, "exact Year 1 latency score parity"):
            compare({"year1": rows, "year2": rows}, [2, 3], prior)


if __name__ == "__main__":
    unittest.main()
