"""T1/T2 authored repeat-seam, affine-contraction and strict-proof controls."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import kernel
import audit
import record


class RepeatControls(unittest.TestCase):
    data_tier = 'T2 authored rational tapes and scalar ODE fixtures;no source census'

    def test_truncated_off_refused(self):
        h = [(Q(0), Q(1), True), (Q(1), Q(11, 10), False)]
        self.assertEqual(kernel.cyclic_dwell(h, Q(1, 2), Q(1, 5))['repeat_dwell_status'], 'REFUTED_REPEAT_DWELL')

    def test_off_equality_allowed(self):
        h = [(Q(0), Q(1), True), (Q(1), Q(6, 5), False)]
        self.assertEqual(kernel.cyclic_dwell(h, Q(1, 2), Q(1, 5))['repeat_dwell_status'], 'CERTIFIED_REPEAT_DWELL')

    def test_short_tail_on_merges(self):
        h = [(Q(0), Q(1), True), (Q(1), Q(2), False), (Q(2), Q(21, 10), True)]
        result = kernel.cyclic_dwell(h, Q(1, 2), Q(1, 2))
        self.assertEqual(result['cyclic_min_on_h'], Q(11, 10))
        self.assertTrue(result['cyclic_on_dwell_ok'])
        self.assertEqual(result['seam_kind'], 'MERGED_ON_RUN')

    def test_initial_on_still_checked(self):
        h = [(Q(0), Q(1, 10), True), (Q(1, 10), Q(11, 10), False), (Q(11, 10), Q(3), True)]
        result = kernel.cyclic_dwell(h, Q(1, 2), Q(1, 2))
        self.assertTrue(result['cyclic_on_dwell_ok'])
        self.assertFalse(result['initial_on_dwell_ok'])

    def test_constant_on_no_fictitious_restarts(self):
        result = kernel.cyclic_dwell([(Q(0), Q(1, 10), True)], Q(1), Q(1))
        self.assertEqual(result['cyclic_run_count'], 0)
        self.assertEqual(result['repeat_dwell_status'], 'CERTIFIED_REPEAT_DWELL')

    def test_exact_on_off_cycle_count(self):
        result = kernel.cyclic_dwell([(Q(0), Q(1), True), (Q(1), Q(2), False)], Q(1), Q(1))
        self.assertEqual(result['cyclic_run_count'], 2)

    def test_gap_refused(self):
        with self.assertRaises(ValueError):
            kernel.cyclic_dwell([(Q(0), Q(1), True), (Q(2), Q(3), False)], Q(1), Q(1))

    def test_same_state_partition_refused(self):
        with self.assertRaises(ValueError):
            kernel.cyclic_dwell([(Q(0), Q(1), True), (Q(1), Q(2), True)], Q(1), Q(1))

    def test_integer_state_refused(self):
        with self.assertRaises(ValueError):
            kernel.cyclic_dwell([(Q(0), Q(1), 1)], Q(1), Q(1))

    def test_off_start_refused(self):
        with self.assertRaises(ValueError):
            kernel.cyclic_dwell([(Q(0), Q(1), False)], Q(1), Q(1))

    def test_empty_tape_refused(self):
        with self.assertRaises(ValueError):
            kernel.cyclic_dwell([], Q(1), Q(1))

    def test_reversed_interval_refused(self):
        with self.assertRaises(ValueError):
            kernel.cyclic_dwell([(Q(0), Q(-1), True)], Q(1), Q(1))

    def test_nonpositive_dwell_refused(self):
        with self.assertRaises(ValueError):
            kernel.cyclic_dwell([(Q(0), Q(1), True)], Q(0), Q(1))

    def test_triple_tape_agrees_all_authored_seams(self):
        tapes = [[(Q(0), Q(1), True)], [(Q(0), Q(1), True), (Q(1), Q(11, 10), False)],
            [(Q(0), Q(1), True), (Q(1), Q(2), False), (Q(2), Q(21, 10), True)]]
        for h in tapes:
            with self.subTest(h=h):
                self.assertEqual(kernel.cyclic_dwell(h, Q(1, 2), Q(1, 5)), audit.dwell(h, Q(1, 2), Q(1, 5)))

    def test_affine_iterates_equal_convex_formula(self):
        alpha, offset, initial = Q(1, 3), Q(2), Q(-4)
        fixed = offset/(1-alpha)
        current = initial
        for n in range(8):
            self.assertEqual(current, (1-alpha**n)*fixed+alpha**n*initial)
            current = alpha*current+offset

    def test_closed_interval_convexity(self):
        for n in range(32):
            point = (1-Q(2, 3)**n)*Q(1, 4)+Q(2, 3)**n*Q(3, 4)
            self.assertTrue(Q(1, 4) <= point <= Q(3, 4))

    def test_first_violation_retains_reason(self):
        self.assertEqual(kernel.future_status('VIOLATION_WITNESS', 'VIOLATION_WITNESS'), 'REFUTED_IN_FIRST_48H')

    def test_both_certificates_required(self):
        self.assertEqual(kernel.future_status('CERTIFIED_ALL_PHASES', 'CERTIFIED_ALL_PHASES'), 'CERTIFIED_ALL_FUTURE_TIMES')

    def test_limit_violation_is_finite(self):
        self.assertEqual(kernel.future_status('CERTIFIED_ALL_PHASES', 'VIOLATION_WITNESS'), 'REFUTED_AFTER_FINITE_REPETITIONS')

    def test_unknown_limit_stays_unresolved(self):
        self.assertEqual(kernel.future_status('CERTIFIED_ALL_PHASES', 'BOUNDARY_UNRESOLVED'), 'UNRESOLVED')

    def test_numerical_paths_independently_enclose(self):
        h = [(Q(0), Q(1), True), (Q(1), Q(2), False)]
        a = kernel.path(h, Q(2), Q(0), Q(-1), Q(4))
        b = audit.path(h, Q(2), Q(0), Q(-1), Q(4))
        self.assertGreater(audit.compare(record.pack(a), b), 0)

    def test_periodic_path_closes(self):
        h = [(Q(0), Q(1), True), (Q(1), Q(2), False)]
        path = kernel.path(h, Q(2), Q(0), Q(-1), Q(4))
        a, b = path['closed_base_nodes'][0][1], path['closed_base_nodes'][-1][1]
        self.assertLessEqual(max(a[0], b[0]), min(a[1], b[1]))
        self.assertTrue(0 < path['contraction'][0] < path['contraction'][1] < 1)

    def test_periodic_equality_is_comfortable(self):
        p = {'closed_base_min_c': (Q(0), Q(0)), 'closed_base_max_c': (Q(1), Q(1))}
        self.assertEqual(kernel.limit_status(p, (Q(0), Q(0)), [Q(0), Q(1)])['periodic_comfort_status'], 'CERTIFIED_ALL_PHASES')

    def test_limit_overlap_not_strict_failure(self):
        p = {'closed_base_min_c': (Q(-1, 10), Q(1, 10)), 'closed_base_max_c': (Q(1), Q(1))}
        self.assertEqual(kernel.limit_status(p, (Q(0), Q(0)), [Q(0), Q(1)])['periodic_comfort_status'], 'BOUNDARY_UNRESOLVED')

    def proof_fixture(self):
        return {'closed_base_nodes': [(Q(0), (Q(2), Q(2)))], 'closing_center_offset_K': (Q(2), Q(2)),
            'contraction': (Q(1, 2), Q(1, 2))}

    def test_constructive_bound_is_strict(self):
        p = self.proof_fixture()
        proof = kernel.future_witness(p, (Q(0), Q(0)), [Q(0), Q(1)], Q(2), 4096)
        self.assertEqual(proof['cycle_count'], 2)
        self.assertEqual(proof['time_h'], 4)
        self.assertFalse(proof['minimum_violation_time_claimed'])
        audit.check_future(record.pack(proof), p, (Q(0), Q(0)), [Q(0), Q(1)], Q(2), 4096)

    def test_false_future_bound_refused(self):
        p = self.proof_fixture()
        proof = record.pack(kernel.future_witness(p, (Q(0), Q(0)), [Q(0), Q(1)], Q(2), 4096))
        proof['transient_error_upper_K'] = '0'
        with self.assertRaises(ValueError):
            audit.check_future(proof, p, (Q(0), Q(0)), [Q(0), Q(1)], Q(2), 4096)

    def test_future_cap_refused(self):
        with self.assertRaises(ValueError):
            kernel.future_witness(self.proof_fixture(), (Q(0), Q(0)), [Q(0), Q(1)], Q(2), 1)

    def test_no_strict_future_margin_refused(self):
        with self.assertRaises(ValueError):
            kernel.future_witness(self.proof_fixture(), (Q(0), Q(0)), [Q(0), Q(2)], Q(2), 4096)

    def test_interval_promotion_refused(self):
        with self.assertRaises(ValueError):
            audit.compare(['0', '0'], (Q(1), Q(2)))

    def test_boolean_promotion_refused(self):
        with self.assertRaises(ValueError):
            audit.compare(1, True)

    def test_duplicate_json_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)/'duplicate.json'
            p.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError):
                record.load(p)


if __name__ == '__main__':
    unittest.main()
