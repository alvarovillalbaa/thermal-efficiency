"""Authored analytic, domain and adversarial controls; not measured evidence."""
from decimal import Decimal,localcontext
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]));import kernel as k;import audit


class StartControls(unittest.TestCase):
    def setUp(self):
        self.p={'target':Q(20),'B':Q(20),'span':Q(0),'tau':Q(25),'period':Q(24),'horizon':Q(48),'low':Q('19.5'),'high':Q('20.5')}

    def test_01_zero_decay(self):self.assertEqual(k.decay(Q(0)),[1,1])

    def test_02_decay_decimal(self):
        with localcontext() as ctx:
            ctx.prec=100
            for x in [Q(1,1000),Q(1,3),Q(2)]:
                v=Q((-Decimal(x.numerator)/Decimal(x.denominator)).exp());a=k.decay(x);self.assertTrue(a[0]<=v<=a[1])

    def test_03_exponential_semigroup(self):
        a=k.mul(k.decay(Q(1,3)),k.decay(Q(2,3)));b=k.decay(Q(1));self.assertLessEqual(max(a[0],b[0]),min(a[1],b[1]))

    def test_04_decay_domains(self):
        for x in [Q(-1),Q(201,100)]:
            with self.assertRaises(ValueError):k.decay(x)

    def test_05_independent_exp(self):
        for x in [Q(0),Q(7,19),Q(48,25)]:
            a,b=k.decay(x),audit.exp_negative(x);self.assertTrue(a[0]<=b[0]<=b[1]<=a[1])

    def test_06_pi_identities(self):
        a,b=k.pi_bounds(),audit.independent_pi();self.assertTrue(a[0]<=b[0]<=b[1]<=a[1])

    def test_07_cos_critical_points(self):
        for t,v in [(0,1),(6,0),(12,-1),(18,0),(24,1)]:
            a=k.cosine(Q(t),Q(24));self.assertTrue(a[0]<=v<=a[1])

    def test_08_cos_periodicity(self):self.assertEqual(k.cosine(Q(5,3),Q(24)),k.cosine(Q(77,3),Q(24)))

    def test_09_cos_range_critical_interior(self):self.assertEqual(k.cosine_range(Q(10),Q(26),Q(24)),[-1,1])

    def test_10_cosine_half_angle(self):
        for t in [Q(1),Q(7),Q(11),Q(37)]:
            a=k.cosine(t,Q(24));s=audit.half_angle_square(t,Q(24));b=[1-2*s[1],1-2*s[0]];self.assertTrue(a[0]<=b[0]<=b[1]<=a[1])

    def test_11_root(self):
        for x in [Q(0),Q(1),Q(2),Q(9,4)]:
            a=k.root([x,x]);self.assertTrue(a[0]**2<=x<=a[1]**2)

    def test_12_gain_domain(self):
        with self.assertRaises(ValueError):k.gain(Q(0),Q(24))

    def test_13_weather_zero_initial(self):self.assertEqual(k.weather(Q(0),Q(0),Q(25),Q(24),Q(5),k.gain(Q(25),Q(24))),[0,0])

    def test_14_weather_zero_amplitude(self):self.assertEqual(k.weather(Q(3),Q(40),Q(25),Q(24),Q(0),k.gain(Q(25),Q(24))),[0,0])

    def test_15_response_crosscheck(self):
        for a,b in [(Q(0),Q(1)),(Q(5),Q(15)),(Q(22),Q(37))]:
            p=k.weather(a,b,Q(25),Q(24),Q(3),k.gain(Q(25),Q(24)));r=audit.response_radius(a,b,Q(25),Q(24),Q(3));self.assertTrue(p[0]<=r[0]<=r[1]<=p[1])

    def test_16_norm_identity(self):
        for c,s in [(Q(3,5),Q(4,5)),(Q(-5,13),Q(12,13)),(Q(1),Q(0))]:
            for beta,e in [(Q(2),Q(1,3)),(Q(7,5),Q(2,7))]:
                a=(c+beta*s-e)/(1+beta**2);b=(s-beta*c+beta*e)/(1+beta**2)
                self.assertEqual(a*a+b*b,(1+e*e-2*e*c)/(1+beta*beta))

    def test_17_affine_fixed_point(self):self.assertEqual(k.step([Q(20)]*2,Q(20),Q(7),Q(25)),[20,20])

    def test_18_monotone_hold(self):
        a=k.step([Q(20)]*2,Q(100),Q(1),Q(25));b=k.step([Q(20)]*2,Q(100),Q(2),Q(25));self.assertTrue(20<a[0]<=a[1]<b[0]<=b[1]<100)

    def test_19_schedule_complete(self):
        a=k.schedule(Q(7,3),Q(2,5),Q(9));b=audit.holds(Q(7,3),Q(2,5),Q(9));self.assertEqual([(v['left_h'],v['right_h'],v['on']) for v in a],[(v['left'],v['right'],v['on']) for v in b])
        self.assertEqual(a[0]['left_h'],0);self.assertEqual(a[-1]['right_h'],9);self.assertTrue(all(x['right_h']==y['left_h'] for x,y in zip(a,a[1:])))

    def test_20_cover_partition(self):self.assertEqual(audit.read_cover('100',Q(0),Q(4)),[(0,2),(2,4)])

    def test_21_cover_refusals(self):
        for s in ['', '1','000','10','x']:
            with self.assertRaises(ValueError):audit.read_cover(s,Q(0),Q(1))

    def test_22_constant_thermal_certificate(self):
        r=k.certify(self.p,Q(4),Q(1,2),Q(0),Q(1,4),{'maximum_cover_depth':12});self.assertEqual(r['status'],'CERTIFIED_ALL_PHASES');self.assertEqual(r['certified_all_time_temperature_range_c'],[Q('19.75'),Q('20.25')])

    def test_23_initial_band_exact_at_zero(self):
        p=dict(self.p,B=Q(0),span=Q(100));h=k.schedule(Q(1),Q(1,2),Q(48))[0]
        r=k.point(Q(0),h,[Q(20)]*2,Q(100),p,Q(5),Q(1,4),k.gain(Q(25),Q(24)))
        self.assertEqual(r['lower_phase_envelope_c'],[Q('19.75')]*2);self.assertEqual(r['upper_phase_envelope_c'],[Q('20.25')]*2)

    def test_24_violation_and_initial_refusal(self):
        p=dict(self.p,B=Q(0),span=Q(100));r=k.certify(p,Q(1),Q(1,2),Q(0),Q(0),{'maximum_cover_depth':12});self.assertEqual(r['status'],'VIOLATION_WITNESS');self.assertGreater(r['witness']['upper_phase_envelope_c'][0],Q('20.5'))
        with self.assertRaises(ValueError):k.certify(p,Q(1),Q(1,2),Q(0),Q(1),{'maximum_cover_depth':12})


if __name__=='__main__':unittest.main()
