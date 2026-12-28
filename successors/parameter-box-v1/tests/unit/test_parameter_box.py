"""T1 exact algebra/records and T2 authored scalar RC controls."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import independent as secondary
import kernel
import record


class Bounds(unittest.TestCase):
    def test_whole_cycle_on_time(self):
        self.assertEqual(kernel.on_time(3, Q(1, 4), 6), Q(3, 2))

    def test_truncated_tape_differs_from_ideal_duty(self):
        self.assertEqual(kernel.on_time(3, Q(1, 4), 4), Q(3, 2))
        self.assertNotEqual(kernel.on_time(3, Q(1, 4), 4), 4*Q(1, 4))

    def test_partial_first_on(self):
        self.assertEqual(kernel.on_time(3, Q(1, 2), 1), 1)

    def test_independent_tape_matches(self):
        for L in [Q(1, 10), 3, Q(7, 3)]:
            for d in [Q(1, 7), Q(1, 4), Q(2, 3)]:
                for F in [1, 4, 48]:
                    self.assertEqual(kernel.on_time(L, d, F), secondary.tape(L, d, F)[0])

    def test_bad_tape_domain(self):
        for a in [(0, Q(1, 2), 1), (1, 0, 1), (1, 1, 1), (1, Q(1, 2), 0)]:
            with self.subTest(a=a), self.assertRaises(ValueError):
                kernel.on_time(*a)

    def test_weather_band_separation(self):
        f = kernel.frontier(1, 19, 21, -10, 3, 10, 1)
        self.assertEqual(f['weather_comfort_separation_upper_K'], 34)

    def test_independent_frontier(self):
        for air in [-10, 20, 40]:
            args = [Q(1, 5), Q(39, 2), Q(41, 2), air, 3, Q(33, 2), Q(1, 25)]
            self.assertEqual(kernel.frontier(*args), secondary.frontier(*args))

    def test_worked_frontier(self):
        f = kernel.frontier(1, 0, 2, 0, 0, 1, 1)
        self.assertEqual(f['capacitance_frontier_coefficient_kw'], 4)
        self.assertEqual(f['conductance_frontier_coefficient_kw'], 2)
        self.assertEqual(f['closed_common_relative_radius'], Q(1, 6))

    def test_closed_frontier_equality(self):
        f = kernel.frontier(1, 0, 2, 0, 0, 1, 1)
        r = kernel.classify(1, 1, 0, 2, 0, 1, 1, f, Q(1, 8), Q(1, 4), False)
        self.assertEqual(r['frontier_slack_kw'], 0)
        self.assertEqual(r['residual_upper_kw'], 1)
        self.assertEqual(r['status'], 'CERTIFIED_ALL_CONSTANT_PARAMETER_MEMBERS')

    def test_independent_closed_equality(self):
        f = kernel.frontier(1, 0, 2, 0, 0, 1, 1)
        a = kernel.classify(1, 1, 0, 2, 0, 1, 1, f, Q(1, 8), Q(1, 4), False)
        b = secondary.classify(1, 1, 0, 2, 0, 1, 1, 1, f, Q(1, 8), Q(1, 4), False)
        self.assertEqual(a, b)

    def test_zero_box(self):
        f = kernel.frontier(1, 0, 2, 0, 0, 1, 1)
        self.assertEqual(kernel.classify(1, 1, 0, 2, 0, 1, 1, f, 0, 0, False)['status'], 'CERTIFIED_ALL_CONSTANT_PARAMETER_MEMBERS')

    def test_nominal_failure_refutes_even_zero(self):
        r = kernel.classify(1, 1, 0, 2, 0, 1, None, None, 0, 0, True)
        self.assertEqual(r['status'], 'REFUTED_BY_NOMINAL_MEMBER')
        self.assertIsNone(r['residual_upper_kw'])

    def test_nominal_failure_larger_box(self):
        self.assertEqual(kernel.classify(1, 1, 0, 2, 0, 1, None, None, Q(1, 4), Q(1, 4), True)['status'], 'REFUTED_BY_NOMINAL_MEMBER')

    def test_mean_refutation(self):
        f = kernel.frontier(1, Q(9, 10), Q(11, 10), 0, 0, 1, Q(1, 100))
        r = kernel.classify(1, 1, Q(9, 10), Q(11, 10), 0, 1, Q(1, 100), f, 0, Q(1, 5), False)
        self.assertEqual(r['status'], 'REFUTED_BY_PERIODIC_MEAN')
        self.assertEqual(r['mean_witness']['periodic_mean_temperature_c'], Q(5, 4))
        self.assertEqual(r['mean_witness']['strict_mean_margin_K'], Q(3, 20))

    def test_capacitance_only_can_remain_unresolved(self):
        f = kernel.frontier(1, Q(9, 10), Q(11, 10), 0, 0, 1, Q(1, 100))
        self.assertEqual(kernel.classify(1, 1, Q(9, 10), Q(11, 10), 0, 1, Q(1, 100), f, Q(1, 2), 0, False)['status'], 'PARAMETER_BOX_UNRESOLVED')

    def test_mean_boundary_not_refuted(self):
        f = kernel.frontier(1, Q(3, 4), Q(5, 4), 0, 0, 1, Q(1, 100))
        r = kernel.classify(1, 1, Q(3, 4), Q(5, 4), 0, 1, Q(1, 100), f, 0, Q(1, 5), False)
        self.assertIsNone(r['mean_witness'])
        self.assertEqual(r['status'], 'PARAMETER_BOX_UNRESOLVED')

    def test_bad_parameter_box(self):
        f = kernel.frontier(1, 0, 2, 0, 0, 1, 1)
        for c, h in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            with self.subTest(c=c, h=h), self.assertRaises(ValueError):
                kernel.classify(1, 1, 0, 2, 0, 1, 1, f, c, h, False)

    def test_whole_box_residual_control(self):
        c, h = Q(1, 8), Q(1, 4)
        bound = ((c+h)*2+c)/(1-c)
        for i in range(9):
            for j in range(9):
                rC, rH = 1-c+2*c*Q(i, 8), 1-h+2*h*Q(j, 8)
                self.assertLessEqual(abs(rH/rC-1)*2+abs(1/rC-1), bound)

    def test_projection_residual_is_globally_bounded(self):
        for T in [-100, -1, 0, 1, 2, 3, 100]:
            projected = min(2, max(0, T))
            residual = (Q(5, 4)/Q(7, 8)-1)*(0-projected)+(1/Q(7, 8)-1)
            self.assertLessEqual(abs(residual), 1)

    def test_independent_classifications(self):
        f = kernel.frontier(1, Q(9, 10), Q(11, 10), 0, 0, 1, Q(1, 100))
        for c in [0, Q(1, 1000), Q(1, 4)]:
            for h in [0, Q(1, 1000), Q(1, 4)]:
                self.assertEqual(kernel.classify(1, 1, Q(9, 10), Q(11, 10), 0, 1, Q(1, 100), f, c, h, False),
                    secondary.classify(1, 1, Q(9, 10), Q(11, 10), 0, 1, 1, Q(1, 100), f, c, h, False))

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            record.decode('{"a":1,"a":2}')

    def test_nonfinite_json(self):
        with self.assertRaises(ValueError):
            record.decode('{"a":NaN}')

    def test_exclusive_record(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'out.json'
            record.write(p, {'a': Q(1, 3)})
            with self.assertRaises(FileExistsError):
                record.write(p, {})
            self.assertEqual(record.load(p), {'a': '1/3'})

    def test_path_confinement(self):
        with self.assertRaises(ValueError):
            record.child(record.HERE, '../x')


if __name__ == '__main__':
    unittest.main()
