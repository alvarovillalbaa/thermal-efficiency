"""Exposed T2 algebra/domain controls; no registered matrix is evaluated."""
from decimal import Decimal as D, localcontext
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kernel
import audit
import common

CARD = {'C_kwh_K': '2', 'H_kw_K': '1', 'hp_on_heat_kw': '10', 'target_c': '2', 'internal_gain_kw': '0', 'comfort_c': ['1.5', '2.5']}


class Algebra(unittest.TestCase):
    def test_pi(self):
        a, b = kernel.pi_bounds(), audit.independent_pi()
        self.assertTrue(Q('3.14159') < a[0] <= b[0] <= b[1] <= a[1] < Q('3.14160'))

    def test_square_root_exact(self):
        self.assertEqual(kernel.sqrt_bounds(Q(9, 16)), [Q(3, 4)]*2)

    def test_square_root_irrational(self):
        lo, hi = kernel.sqrt_bounds(Q(2))
        self.assertLess(lo**2, 2); self.assertGreater(hi**2, 2)

    def test_square_root_domain(self):
        with self.assertRaises(ValueError): kernel.sqrt_bounds(Q(-1))

    def test_gain_independent(self):
        a = kernel.gain(Q(2), Q(1), Q(3)); b = audit.independent_gain(Q(2), Q(1), Q(3))
        self.assertTrue(a[0] <= b[0] <= b[1] <= a[1])

    def test_gain_limits(self):
        self.assertLess(kernel.gain(Q(2), Q(1), Q(1))[1], kernel.gain(Q(2), Q(1), Q(100))[0])

    def test_gain_domain(self):
        for C, H, period in [(0, 1, 1), (1, 0, 1), (1, 1, -1)]:
            with self.assertRaises(ValueError): kernel.gain(Q(C), Q(H), Q(period))

    def test_decay(self):
        with localcontext() as ctx:
            ctx.prec = 100
            lo, hi = kernel.decay(Q(3, 2)); d = Q(D('-1.5').exp())
            self.assertTrue(lo <= d <= hi)

    def test_decay_domain(self):
        for x in [Q(-1), Q(7)]:
            with self.assertRaises(ValueError): kernel.decay(x)

    def test_zero_limit(self):
        p = kernel.profile(0, CARD)
        self.assertEqual(kernel.temperatures(Q(0), p), [[Q(2)]*2]*2)

    def test_cycle_map(self):
        p = kernel.profile(0, CARD); q = audit.card(0, CARD); L = Q(1, 3)
        t = kernel.temperatures(L, p); alternate = audit.base(L, q)
        for a, b in zip(t, alternate): self.assertTrue(a[0] <= b[0] <= b[1] <= a[1])

    def test_card_domain(self):
        for key, value in [('C_kwh_K', '0'), ('hp_on_heat_kw', '0'), ('target_c', '20')]:
            with self.assertRaises(ValueError): kernel.profile(0, dict(CARD, **{key: value}))

    def test_phase_matters(self):
        p = kernel.profile(0, CARD); G = [Q(1, 2)]*2
        self.assertEqual(kernel.query(Q(1, 10), p, Q(0), G)['status'], 'FEASIBLE')
        self.assertEqual(kernel.query(Q(1, 10), p, Q(2), G)['status'], 'INFEASIBLE')

    def test_harmonic_identity(self):
        beta, A = Q(7, 3), Q(5)
        cos, sin = A/(1+beta**2), A*beta/(1+beta**2)
        self.assertEqual(cos+beta*sin, A); self.assertEqual(sin-beta*cos, 0)
        self.assertEqual(cos**2+sin**2, A**2/(1+beta**2))

    def test_serialization(self):
        import json
        x = {'value': Q(7, 11)}
        self.assertEqual(common.unpack(json.loads(common.encoded(x))), x)

    def test_negative_period_or_amplitude(self):
        p = kernel.profile(0, CARD)
        with self.assertRaises(ValueError): kernel.temperatures(Q(-1), p)
        with self.assertRaises(ValueError): kernel.query(Q(1), p, Q(-1), [Q(1, 2)]*2)


if __name__ == '__main__':
    unittest.main()
