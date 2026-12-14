"""Authored T2 algebra, limiting cases and numerical cross-checks."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import audit
import mathlib as m
import record


def point(x):
    return (Q(x), Q(x))


class Inventory(unittest.TestCase):
    def path(self, secondary=False, **changes):
        args = dict(period=Q(2), duty=Q(1, 2), horizon=Q(2), tau=Q(1),
                    target=Q(20), base=Q(19), span=Q(2))
        args.update(changes)
        return m.Engine(secondary).path(**args)

    def test_two_hold_fixed_point(self):
        p = self.path()
        r = m.Engine().decay(Q(1))
        exact = m.neg(m.div(m.sub(point(1), r), m.add(point(1), r)))
        self.assertLessEqual(max(p['closing_center_offset_K'][0], exact[0]), min(p['closing_center_offset_K'][1], exact[1]))
        self.assertLess(p['closing_center_offset_K'][1], 0)

    def test_primary_contains_independent(self):
        self.assertGreater(audit.compare(record.pack(self.path()), self.path(True)), 8)

    def test_constant_equilibrium(self):
        for secondary in [False, True]:
            p = self.path(secondary, base=Q(20), span=Q(0))
            self.assertEqual(p['closing_center_offset_K'], point(0))
            self.assertEqual(p['closed_base_min_c'], point(20))
            self.assertEqual(p['closed_base_max_c'], point(20))

    def test_partial_last_hold(self):
        p = self.path(horizon=Q(3, 2))
        self.assertEqual(p['on_hours'], 1)
        self.assertEqual(p['last_hold_h'], Q(1, 2))
        self.assertFalse(p['last_hold_on'])
        self.assertEqual(p['closed_mean_temperature_c'], Q(61, 3))

    def test_endpoint_scan_count(self):
        p = self.path()
        self.assertEqual(p['scheduled_holds'], 2)
        self.assertEqual(p['endpoints_examined'], 3)

    def test_domain_rejected(self):
        for secondary in [False, True]:
            with self.assertRaises((ValueError, AssertionError)):
                self.path(secondary, horizon=Q(3))

    def test_gain_two_engines(self):
        a = m.Engine().gain(Q(25), Q(24))
        b = m.Engine(True).gain(Q(25), Q(24))
        self.assertTrue(a[0] <= b[0] <= b[1] <= a[1])
        self.assertTrue(Q(15, 100) < a[0] < a[1] < Q(16, 100))

    def test_all_band(self):
        self.assertEqual(m.band_status(point(Q(1, 10)), point(Q(1, 20)), Q(1, 4)), 'ALL_PHASE_INITIALS_IN_BAND')

    def test_no_band(self):
        self.assertEqual(m.band_status(point(1), point(Q(1, 10)), Q(1, 4)), 'NO_PHASE_INITIAL_IN_BAND')

    def test_singleton_has_some_exact_phases(self):
        self.assertEqual(m.band_status(point(Q(1, 10)), point(1), Q(0)), 'SOME_PHASES_ONLY')

    def test_band_equality_retained(self):
        self.assertEqual(m.band_status(point(1), point(1), Q(0)), 'BOUNDARY_UNRESOLVED')

    def test_exact_zero_family(self):
        self.assertEqual(m.band_status(point(0), point(0), Q(0)), 'ALL_PHASE_INITIALS_IN_BAND')
        self.assertEqual(m.residual_status(point(0), point(0)), 'IDENTICALLY_ZERO')

    def test_terminal_signs(self):
        self.assertEqual(m.residual_status(point(1), point(2)), 'ALL_POSITIVE')
        self.assertEqual(m.residual_status(point(-2), point(-1)), 'ALL_NEGATIVE')
        self.assertEqual(m.residual_status(point(-1), point(1)), 'BOTH_SIGNS')
        self.assertEqual(m.residual_status(point(0), point(1)), 'BOUNDARY_UNRESOLVED')

    def test_outward_range_not_zero_crossing_proof(self):
        self.assertEqual(m.residual_status((Q(-1), Q(1)), (Q(-1), Q(2))), 'BOUNDARY_UNRESOLVED')

    def test_comfort_separate_from_band(self):
        self.assertEqual(m.comfort_status(point(19), point(20), (Q(39, 2), Q(41, 2))), 'VIOLATION_WITNESS')
        self.assertEqual(m.band_status(point(0), point(1), Q(0)), 'SOME_PHASES_ONLY')

    def test_continuous_comfort_equality(self):
        self.assertEqual(m.comfort_status(point(Q(39, 2)), point(Q(41, 2)), (Q(39, 2), Q(41, 2))), 'CERTIFIED_ALL_PHASES')

    def test_interval_division_and_absolute(self):
        self.assertEqual(m.div(point(1), point(2)), point(Q(1, 2)))
        self.assertEqual(m.absolute((Q(-2), Q(1))), (Q(0), Q(2)))
        with self.assertRaises(ValueError):
            m.div(point(1), (Q(-1), Q(1)))

    def test_corrupt_interval_and_flags_refused(self):
        for outer, inner in [(['0', '1'], point(2)), ({'physical_validation': True}, {'physical_validation': False}),
                             ({'x': 1}, {'x': True}), ({'x': 1, 'extra': 2}, {'x': 1})]:
            with self.assertRaises(ValueError):
                audit.compare(outer, inner)

    def test_not_a_midpoint_initialization(self):
        p = self.path()
        self.assertIn('midpoint_is_not_an_exact_state', p['closure'])
        self.assertNotEqual(*p['closing_center_offset_K'])

    def test_parent_pins_and_record_api(self):
        for name, digest in record.PINS.items():
            self.assertEqual(record.sha(record.PARENT/name), digest)
        self.assertTrue(callable(record.hashlib.sha256))
        self.assertEqual(record.load(record.PARENT/'inputs.json')['initial_half_width_K'], ['0', '1/10', '1/4'])


if __name__ == '__main__':
    unittest.main()
