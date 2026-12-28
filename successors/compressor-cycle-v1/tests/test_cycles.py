"""Exposed development controls on a separate authored T2plant,not the matrix."""
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common
import kernel
import audit


class CycleControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = common.load(common.HERE/'inputs.json')
        cls.protocol = common.load(common.HERE/'protocol.json')
        cls.fixture = dict(cls.inputs, C_kwh_K='8', H_kw_K='0.3', hp_on_heat_kw='10', internal_gain_kw='0.75')
        cls.p = kernel.profile(7, cls.fixture)
        cls.bound = kernel.period_limit(cls.p, cls.protocol)

    def test_zero_exponential(self):
        self.assertEqual(kernel.decay(Q(0), self.protocol), [1, 1])

    def test_distinct_exponential_certificates(self):
        for x in (Q(1, 100), Q(1, 2), Q(3), Q(6)):
            primary = kernel.decay(x, self.protocol); other = audit.decaying_exponential(x)
            self.assertLessEqual(primary[0], other[1])
            self.assertLessEqual(other[0], primary[1])
            self.assertLess(primary[1]-primary[0], Q(1, 10**30))

    def test_exponential_outside_domain(self):
        for x in (Q(-1), Q(7)):
            with self.assertRaises(ValueError):
                kernel.decay(x, self.protocol)

    def test_signed_interval_product(self):
        self.assertEqual(kernel.mul([Q(-2), Q(3)], [Q(-4), Q(5)]), [-12, 15])

    def test_interval_denominator(self):
        with self.assertRaises(ValueError):
            kernel.div([Q(1)]*2, [Q(0), Q(2)])

    def test_outward_rounding_negative(self):
        values = [Q(-1, 3), Q(2, 7)]; rounded = kernel.outward(values)
        self.assertLessEqual(rounded[0], values[0]); self.assertGreaterEqual(rounded[1], values[1])
        self.assertTrue(all((v*2**64).denominator == 1 for v in rounded))

    def test_source_map_interpolation(self):
        self.assertEqual(kernel.profile(0, self.inputs)['cop'], Q(29, 10))

    def test_no_map_extrapolation(self):
        with self.assertRaises(ValueError):
            kernel.profile(-20, self.fixture)

    def test_nonheating_duty_refused(self):
        with self.assertRaises(ValueError):
            kernel.profile(65, self.fixture)

    def test_independent_parameters(self):
        self.assertEqual(self.p, audit.parameters(7, self.fixture))

    def test_zero_period_is_limit(self):
        q = kernel.query(Q(0), self.p, self.protocol)
        self.assertTrue(q['zero_period_is_limit_only'])
        self.assertEqual(q['temperatures']['min_c'], [20, 20])

    def test_negative_period_refused(self):
        with self.assertRaises(ValueError):
            kernel.temperatures(Q(-1), self.p, self.protocol)

    def test_state_enclosure_independent(self):
        q = kernel.query(Q(1, 4), self.p, self.protocol)
        audit.check_query(q, Q(1, 4), self.p, self.protocol)

    def test_period_extremes_monotonic(self):
        states = [kernel.temperatures(L, self.p, self.protocol) for L in (Q(1, 10), Q(1, 5), Q(2, 5))]
        for first, second in zip(states, states[1:]):
            self.assertGreater(first['min_c'][0], second['min_c'][1])
            self.assertLess(first['max_c'][1], second['max_c'][0])

    def test_duty_matches_mean_service(self):
        p = self.p
        self.assertEqual(p['B']+(p['A']-p['B'])*p['duty'], p['target_c'])

    def test_global_period_bracket(self):
        low, high = self.bound['period_bracket_h']
        self.assertLessEqual(high-low, Q(self.protocol['period_bracket_width_h_exact']))
        self.assertEqual(kernel.query(low, self.p, self.protocol)['status'], 'FEASIBLE')
        self.assertEqual(kernel.query(high, self.p, self.protocol)['status'], 'INFEASIBLE')

    def test_short_dwell_has_witness(self):
        case = kernel.dwell_case(self.p, self.bound, Q(1, 20), Q(1, 20), self.protocol)
        self.assertEqual(case['status'], 'FEASIBLE')
        self.assertEqual(case['feasible_witness']['status'], 'FEASIBLE')

    def test_long_dwell_excluded(self):
        case = kernel.dwell_case(self.p, self.bound, Q(4), Q(4), self.protocol)
        self.assertEqual(case['status'], 'INFEASIBLE'); self.assertIsNone(case['feasible_witness'])

    def test_startup_must_fit_on_phase(self):
        with self.assertRaises(ValueError):
            kernel.dwell_case(self.p, self.bound, Q(1, 120), Q(1), self.protocol)

    def test_zone_and_component_energy(self):
        case = kernel.dwell_case(self.p, self.bound, Q(1, 20), Q(1, 20), self.protocol)
        row = kernel.startup(case, self.bound, self.p, Q(1, 100))
        self.assertEqual(row, audit.expected_energy(case, self.bound, self.p, Q(1, 100)))
        self.assertEqual(row['witness']['zone_balance_residual_kwh'], 0)
        self.assertEqual(row['witness']['electrical_total_kwh'], sum(row['witness']['electrical_components'].values()))

    def test_zero_startup_flat_mean_objective(self):
        case = kernel.dwell_case(self.p, self.bound, Q(1, 20), Q(1, 20), self.protocol)
        row = kernel.startup(case, self.bound, self.p, Q(0))
        self.assertEqual(row['optimum']['period_choice'], 'all_admitted_periods')
        self.assertEqual(row['optimum']['relative_input'], 'LOWER')

    def test_mean_cap_does_not_bound_peak(self):
        case = kernel.dwell_case(self.p, self.bound, Q(1, 20), Q(1, 20), self.protocol)
        row = kernel.startup(case, self.bound, self.p, Q(1, 100))
        self.assertTrue(row['witness']['mean_cap_pass']); self.assertFalse(row['witness']['instantaneous_cap_pass'])

    def test_large_startup_can_reverse_input_order(self):
        case = kernel.dwell_case(self.p, self.bound, Q(1, 20), Q(1, 20), self.protocol)
        row = kernel.startup(case, self.bound, self.p, Q(100))
        self.assertEqual(row['optimum']['relative_input'], 'HIGHER')

    def test_unavailable_energy_slots_preserved(self):
        case = kernel.dwell_case(self.p, self.bound, Q(4), Q(4), self.protocol)
        row = kernel.startup(case, self.bound, self.p, Q(1, 100))
        self.assertEqual(row['status'], 'UNAVAILABLE_INFEASIBLE')
        self.assertIsNone(row['optimum']); self.assertIsNone(row['witness'])

    def test_shifted_temperature_refused(self):
        q = kernel.query(Q(1, 4), self.p, self.protocol)
        q['temperatures']['max_c'] = [v+1 for v in q['temperatures']['max_c']]
        with self.assertRaises(ValueError):
            audit.check_query(q, Q(1, 4), self.p, self.protocol)

    def test_zero_limit_not_relabelled_cycle(self):
        q = kernel.query(Q(0), self.p, self.protocol); q['zero_period_is_limit_only'] = False
        with self.assertRaises(ValueError):
            audit.check_query(q, Q(0), self.p, self.protocol)

    def test_strict_exact_records_and_exclusive_write(self):
        with tempfile.TemporaryDirectory(prefix='en04-cycle-control-') as temporary:
            path = Path(temporary)/'value.json'; value = {'q': Q(2, 7)}
            common.write(path, value); self.assertEqual(common.load(path), value)
            with self.assertRaises(FileExistsError):
                common.write(path, deepcopy(value))
            bad = Path(temporary)/'bad.json'
            for raw in ('{"a":1,"a":2}', '{"a":NaN}'):
                bad.write_text(raw)
                with self.assertRaises(ValueError):
                    common.load(bad)


if __name__ == '__main__':
    unittest.main()
