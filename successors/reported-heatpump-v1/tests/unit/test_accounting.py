"""Small authored controls; no complete source matrix before registration."""
import copy
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

STAGE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(STAGE))
import model
import record
import audit


class Accounting(unittest.TestCase):
    def setUp(self):
        self.p = record.load(STAGE / 'protocol.json')
        self.text = (STAGE / 'table6-pmc.tsv').read_text()

    def bad(self, text):
        with self.assertRaises(ValueError):
            model.parse(text, self.p)

    def test_source_cells_not_derived_matrix(self):
        values, cells = model.parse(self.text, self.p)
        self.assertEqual((len(values), len(cells)), (14, 168))

    def test_header(self):
        self.bad(self.text.replace('metric\tyear', 'year\tmetric', 1))

    def test_duplicate_row(self):
        self.bad(self.text+self.text.splitlines()[1]+'\n')

    def test_missing_row(self):
        self.bad('\n'.join(self.text.splitlines()[:-1])+'\n')

    def test_unknown_metric(self):
        self.bad(self.text.replace('Q_heat_kWh', 'Q_unknown_kWh', 1))

    def test_unknown_year(self):
        self.bad(self.text.replace('Y1', 'Y3', 1))

    def test_ragged_row(self):
        self.bad(self.text.replace('\t0.0\t0.0', '\t0.0', 1))

    def test_negative(self):
        self.bad(self.text.replace('56.4', '-56.4', 1))

    def test_precision(self):
        self.bad(self.text.replace('56.4', '56.40', 1))

    def test_nonfinite(self):
        self.bad(self.text.replace('56.4', 'NaN', 1))

    def test_zero_input_is_undefined(self):
        c = model.card('X', 'A', 'heat', F(0), F(0), F(0), F(0), None)
        self.assertIsNone(c['ratio']); self.assertIsNone(c['rounding_overlap'])

    def test_zero_output_positive_input_retained(self):
        c = model.card('X', 'A', 'heat', F(0), F(2), F(0), F(0), None)
        self.assertEqual(c['ratio'], '0'); self.assertEqual(c['status'], 'ZERO_OUTPUT_POSITIVE_INPUT')

    def test_output_without_input_refused(self):
        with self.assertRaises(ValueError):
            model.card('X', 'A', 'cool', F(1), F(0), None, F(0), None)

    def test_resistance_exceeds_electricity(self):
        with self.assertRaises(ValueError):
            model.boundary(F(4), F(1), F(2))

    def test_resistance_exceeds_heat(self):
        with self.assertRaises(ValueError):
            model.boundary(F(1), F(4), F(2))

    def test_zero_remaining_input(self):
        self.assertEqual(model.boundary(F(2), F(1), F(1))['status'], 'UNDEFINED_ZERO_REMAINING_INPUT')

    def test_asymmetric_and_symmetric_boundaries(self):
        b = model.boundary(F(4), F(2), F(1))
        self.assertEqual(b['asymmetric_Q_over_E_minus_R'], '4')
        self.assertEqual(b['unity_bookkeeping_Q_minus_R_over_E_minus_R'], '3')

    def test_nonnegative_printing_box(self):
        self.assertEqual(model.box(F(0), F(1, 20)), [0, F(1, 20)])

    def test_zero_denominator_bound_refused(self):
        with self.assertRaises(ValueError):
            model.ratio_box([F(1), F(2)], [F(0), F(1)])

    def test_closed_rounding_overlap(self):
        c = model.card('X', 'A', 'cool', F(2), F(1), None, F(2), None)
        self.assertTrue(c['rounding_overlap'])

    def test_printed_ratio_mismatch_preserved(self):
        c = model.card('X', 'A', 'cool', F(2), F(1), None, F(9), None)
        self.assertFalse(c['rounding_overlap'])

    def test_weighted_identity_and_zero_output_selection(self):
        cards = [model.card('X', 'A', 'cool', F(6), F(2), None, F(3), None),
                 model.card('X', 'B', 'cool', F(0), F(1), None, F(0), None)]
        g = model.group('X', 'cool', cards)
        self.assertEqual(g['pooled_ratio'], '2'); self.assertTrue(g['weighted_identity'])
        self.assertEqual(g['unweighted_positive_input_ratio'], '3/2')
        self.assertEqual(g['unweighted_positive_output_input_ratio'], '3')

    def test_independent_csv_duplicate_refused(self):
        text = (STAGE / 'table6-pdf.csv').read_text()
        with self.assertRaises(ValueError):
            audit.reconstruct(self.p, text+text.splitlines()[1]+'\n')

    def test_independent_csv_precision_refused(self):
        text = (STAGE / 'table6-pdf.csv').read_text().replace('2122.9', '2122.90', 1)
        with self.assertRaises(ValueError):
            audit.reconstruct(self.p, text)


if __name__ == '__main__':
    unittest.main()
