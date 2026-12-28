"""T1 interval/certificate controls and T2 authored RC/filter fixtures."""
import copy
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import independent as secondary
import kernel
import record
import source

P = {'maximum_cover_depth': 12, 'maximum_cover_leaves_per_job': 16384, 'maximum_witness_cycles': 1048576}


def plan(**changes):
    p = {'job_id': 0, 'source_case_index': 0, 'case_id': 'authored-control', 'source_case_sha256': '0'*64,
        'source_tape_sha256': '0'*64, 'source_case_id': 'authored-control', 'C_kwh_K': '2', 'H_kw_K': '1',
        'air_c': '0', 'amplitude_K': '0', 'initial_half_width_K': '1/4', 'heat_period_h': '1', 'duty': '1/2',
        'scheduled_holds': 8, 'target_c': '1', 'comfort_c': ['0', '2'], 'internal_gain_kw': '1',
        'hp_on_heat_kw': '0', 'horizon_h': '4', 'weather_period_h': '2'}
    p.update(changes)
    return p


def early_only():
    return plan(air_c='-1', internal_gain_kw='2', amplitude_K='1', initial_half_width_K='0', comfort_c=['4/5', '6/5'])


class Arithmetic(unittest.TestCase):
    def test_zero_decay(self):
        self.assertEqual(kernel.decay(Q(0)), [1, 1])

    def test_extended_decay_contains_secondary(self):
        for x in [Q(1, 10), Q(2), Q(16, 5), Q(4)]:
            a, b = kernel.decay(x)
            c, d = secondary.decay(x)
            self.assertTrue(a <= c <= d <= b)

    def test_decay_domain(self):
        for x in [Q(-1), Q(5)]:
            with self.subTest(x=x), self.assertRaises(ValueError):
                kernel.decay(x)

    def test_cosine_half_angle_radius(self):
        a, b = kernel.weather(Q(1, 4), Q(1, 2), Q(2), Q(2), Q(1))
        c, d = secondary.weather(Q(1, 4), Q(1, 2), Q(2), Q(2), Q(1))
        self.assertTrue(a <= c <= d <= b)

    def test_zero_initial_weather_response(self):
        self.assertEqual(kernel.weather(Q(0), Q(0), Q(2), Q(2), Q(1)), [0, 0])

    def test_capacity_filter_identity(self):
        # tau1=1,tau2=2: S=1-2e^(-t/2)+e^(-t), 2S'+S=1-e^(-t).
        S = {Q(0): Q(1), Q(-1, 2): Q(-2), Q(-1): Q(1)}
        forced = {k: (2*k+1)*v for k, v in S.items() if (2*k+1)*v}
        self.assertEqual(forced, {Q(0): Q(1), Q(-1): Q(-1)})

    def test_capacity_pointwise_order_can_reverse(self):
        first = [kernel.step([Q(0)]*2, Q(1), Q(1), tau) for tau in [Q(1), Q(2)]]
        later = [kernel.step(v, Q(0), Q(1), tau) for v, tau in zip(first, [Q(1), Q(2)])]
        self.assertGreater(first[0][0], first[1][1])
        self.assertLess(later[0][1], later[1][0])

    def test_conductance_barrier_order(self):
        values = [kernel.step([Q(1)]*2, 1/H, Q(1), 2/H) for H in [Q(4, 5), Q(1), Q(6, 5)]]
        self.assertTrue(values[2][1] < values[1][0] <= values[1][1] < values[0][0])


class ContinuousProofs(unittest.TestCase):
    def test_constant_control_all_future(self):
        result = kernel.execute(plan(), P)
        self.assertEqual(result['status'], 'CRITICAL_PLANT_CERTIFIED_ALL_FUTURE')
        self.assertEqual(result['first_horizon']['cover_leaves'], 8)
        self.assertEqual(result['periodic']['endpoint_count'], 9)

    def test_independent_complete_certificate(self):
        p = plan()
        result = kernel.execute(p, P)
        self.assertEqual(secondary.check_job(result, p, P), {'cover_leaves': 8, 'periodic_endpoints': 9, 'finite_witnesses': 0})

    def test_closed_comfort_boundary(self):
        p = plan(internal_gain_kw='0', initial_half_width_K='0')
        r = kernel.execute(p, P)
        self.assertEqual(r['periodic']['periodic_temperature_min_c'], [0, 0])
        self.assertEqual(r['status'], 'CRITICAL_PLANT_CERTIFIED_ALL_FUTURE')
        secondary.check_job(r, p, P)

    def test_first_horizon_alone_can_fail(self):
        p = early_only()
        r = kernel.execute(p, P)
        self.assertEqual(r['first_horizon']['status'], 'VIOLATION_WITNESS')
        self.assertEqual(r['periodic']['status'], 'CERTIFIED_ALL_PHASES')
        secondary.check_job(r, p, P)

    def test_periodic_limit_alone_can_fail(self):
        p = plan(C_kwh_K='10', hp_on_heat_kw='1', initial_half_width_K='0', comfort_c=['3/4', '5/4'])
        r = kernel.execute(p, P)
        self.assertEqual(r['first_horizon']['status'], 'CERTIFIED_ALL_PHASES')
        self.assertEqual(r['periodic']['status'], 'VIOLATION_WITNESS')
        secondary.check_job(r, p, P)

    def test_cover_cap_is_unresolved(self):
        p = early_only()
        limited = {**P, 'maximum_cover_depth': 0}
        r = kernel.execute(p, limited)
        self.assertEqual(r['first_horizon']['status'], 'UNRESOLVED')
        self.assertEqual(r['status'], 'CRITICAL_PLANT_UNRESOLVED')
        secondary.check_job(r, p, limited)

    def test_cold_outdoor_hypothesis_required(self):
        with self.assertRaises(ValueError):
            kernel.execute(plan(air_c='1'), P)

    def test_illegal_initial_band_refused(self):
        with self.assertRaises(ValueError):
            kernel.execute(plan(initial_half_width_K='2'), P)

    def test_unchanged_tape_count(self):
        with self.assertRaises(ValueError):
            kernel.execute(plan(scheduled_holds=7), P)

    def test_missing_hold_cover_refused(self):
        p = plan()
        r = kernel.execute(p, P)
        r['first_horizon']['cover_trees'].pop()
        with self.assertRaises(ValueError):
            secondary.check_job(r, p, P)

    def test_trailing_cover_node_refused(self):
        p = plan()
        r = kernel.execute(p, P)
        r['first_horizon']['cover_trees'][0] += '0'
        with self.assertRaises(ValueError):
            secondary.check_job(r, p, P)

    def test_illegal_point_member_refused(self):
        p = plan()
        r = kernel.execute(p, P)
        r['C_kwh_K'] = '3'
        with self.assertRaises(ValueError):
            secondary.check_job(r, p, P)

    def test_boolean_leaf_count_refused(self):
        p = early_only()
        r = kernel.execute(p, P)
        r['first_horizon']['cover_leaves'] = False
        with self.assertRaises(ValueError):
            secondary.check_job(r, p, P)

    def test_finite_phase_meaning_refused(self):
        p = early_only()
        r = kernel.execute(p, P)
        r['first_horizon']['phase_recipe'] = 'phase reset at every step'
        with self.assertRaises(ValueError):
            secondary.check_job(r, p, P)

    def test_false_periodic_cycle_refused(self):
        p = plan(C_kwh_K='10', hp_on_heat_kw='1', initial_half_width_K='0', comfort_c=['3/4', '5/4'])
        r = kernel.execute(p, P)
        r['periodic']['finite_witness']['cycle_count'] = 0
        with self.assertRaises(ValueError):
            secondary.check_job(r, p, P)

    def test_metadata_plans_match_before_new_matrix(self):
        prior, repeat, finite, card, inputs = record.parents()
        a = source.plans(prior, repeat, card, inputs)
        b = secondary.plans(prior, repeat, card, inputs)
        self.assertEqual(record.encoded(a), record.encoded(b))
        self.assertEqual([len(x) for x in a], [114, 90])


class Records(unittest.TestCase):
    def test_strict_json(self):
        for raw in ['{"x":1,"x":2}', '{"x":NaN}']:
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                record.decode(raw)

    def test_exclusive_write(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'r.json'
            record.write(p, {'x': Q(1, 3)})
            with self.assertRaises(FileExistsError):
                record.write(p, {})

    def test_confined_path(self):
        with self.assertRaises(ValueError):
            record.child(record.HERE, '../outside')

    def test_boolean_identity(self):
        self.assertNotEqual(record.encoded({'id': 0}), record.encoded({'id': False}))


if __name__ == '__main__':
    unittest.main()
