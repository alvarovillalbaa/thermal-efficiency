import importlib.util
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('source_inventory', Path(__file__).resolve().parents[2]/'inventory.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class IntakeTests(unittest.TestCase):
    def test_missing_is_not_zero(self):
        for v in ['', 'NA', 'NaN', 'nan']:
            self.assertIsNone(module.number(v))
        self.assertEqual(module.number('0'), 0)

    def test_negative_and_exponent_preserved(self):
        self.assertEqual(str(module.number('-1.25e-2')), '-1/80')

    def test_reject_infinity(self):
        for v in ['inf', '-Infinity', '1,000', ' 1', 'NULL', '1/2']:
            with self.assertRaises(ValueError):
                module.number(v)

    def test_exact_long_decimal(self):
        self.assertEqual(str(module.number('0.10000000000000000001')), '10000000000000000001/100000000000000000000')

    def test_duplicate_channel_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'x.csv'
            p.write_text('a,a\n1,2\n')
            with self.assertRaises(ValueError):
                module.rows(p)

    def test_short_row_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'x.csv'
            p.write_text('a,b\n1\n')
            with self.assertRaises(ValueError):
                module.rows(p)

    def test_DST_offsets_are_distinct_instants(self):
        a = module.datetime.fromisoformat('2013-11-03 01:00:00-04:00')
        b = module.datetime.fromisoformat('2013-11-03 01:00:00-05:00')
        self.assertEqual((b-a).total_seconds(), 3600)


if __name__ == '__main__':
    unittest.main()
