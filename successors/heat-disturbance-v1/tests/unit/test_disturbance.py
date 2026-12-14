"""T1 positive-kernel identities and T2 complete radius/support controls."""
from fractions import Fraction as Q
import math
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(HERE))
import audit
import kernel
import record
import source


def fixture(A=Q(0),rho=Q(1,4)):
    lib=record.arithmetic()
    p={'target':Q(20),'B':Q(20),'span':Q(0),'tau':Q(25),'H':Q(1,5),
        'low':Q(39,2),'high':Q(41,2),'horizon':Q(48),'period':Q(24)}
    R=[A*v for v in lib.gain(p['tau'],p['period'])]
    parent={'case_id':'fixture','source_case_id':'fixture','amplitude_K':str(A),'initial_half_width_K':str(rho),
        'weather_radius_K':R,'periodic_temperature_min_c':[20-R[1],20-R[0]],'periodic_temperature_max_c':[20+R[0],20+R[1]]}
    schedule={'closed_base_nodes':[[Q(t),[Q(20)]*2]for t in [0,24,48]],'closing_center_offset_K':[Q(0)]*2,
        'contraction':lib.decay(Q(48,25))}
    protocol={'radius_width_target_kw':'1/10000','maximum_cover_depth':24,'maximum_cover_leaves_per_case':65536,'maximum_constructive_cycles':4096}
    secondary=record.arithmetic(secondary=True)
    holds=secondary.holds(Q(48),Q(1,2),Q(48))
    model={'p':p,'holds':holds,'starts':[[Q(20)]*2 for _ in holds],
        'nodes':[(Q(t),[Q(20)]*2)for t in [0,24,48]],'alpha':secondary.exp_negative(Q(48,25)),
        'center':[Q(0)]*2,'schedule':schedule}
    ctx={'lib':secondary,'models':{'fixture':model},'leaf_cache':{},'protocol':protocol}
    return p,parent,schedule,protocol,ctx


class DisturbanceTests(unittest.TestCase):
    def test_zero_initial_error(self):
        for D in [0,.001,.1]:
            self.assertEqual(D/.2*(1-math.exp(0)),0)

    def test_constant_extreme_matches_convolution(self):
        C,H,D,t=5,.2,.1,9
        expected=D/H*(1-math.exp(-H*t/C))
        midpoint=sum(math.exp(-H*(t-(i+.5)*t/10000)/C)*D/C*t/10000 for i in range(10000))
        self.assertAlmostEqual(expected,midpoint,places=9)

    def test_arbitrary_held_disturbances_stay_inside_tube(self):
        D,H,tau=.1,.2,25
        delta=t=0
        for i in range(60):
            dt=(i%5+1)/7
            e=math.exp(-dt/tau)
            d=D*((i*7%13)/6-1)
            delta=e*delta+(1-e)*d/H
            t+=dt
            self.assertLessEqual(abs(delta),D/H*(1-math.exp(-t/tau))+1e-12)

    def test_exact_constant_radius(self):
        p,c,s,pr,ctx=fixture()
        r=kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)
        self.assertEqual(r['status'],'RADIUS_ENCLOSED')
        self.assertEqual(r['radius_interval_kw'],[Q(1,10),Q(1,10)])

    def test_transient_certificate_improves_steady_tube(self):
        p,c,s,pr,ctx=fixture()
        r=kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)
        naive=p['H']*(Q(1,2)-Q(1,4))
        self.assertGreater(r['radius_interval_kw'][0],naive)

    def test_finite_start_can_limit_radius(self):
        p,c,s,pr,ctx=fixture(Q(1))
        r=kernel.radius(p,Q(48),Q(1,2),Q(1),Q(1,4),c,s,pr)
        self.assertEqual(r['status'],'RADIUS_ENCLOSED')
        self.assertEqual(r['upper_support']['kind'],'FINITE_POINT')
        self.assertLess(r['radius_interval_kw'][1],Q(3,50))

    def test_dense_t2_reference_inside_certified_resolution(self):
        p,c,s,pr,ctx=fixture(Q(1))
        r=kernel.radius(p,Q(48),Q(1,2),Q(1),Q(1,4),c,s,pr)
        tau,period,rho,H=25,24,.25,.2
        gain=1/math.sqrt(1+(2*math.pi*tau/period)**2)
        values=[]
        for i in range(1,10001):
            t=48*i/10000
            e=math.exp(-t/tau)
            R=gain*math.sqrt(1+e*e-2*e*math.cos(2*math.pi*t/period))
            values.append(H*(.5-rho*e-R)/(1-e))
        measured=min(values)
        self.assertLessEqual(float(r['radius_interval_kw'][0]),measured+1e-10)
        self.assertLess(abs(measured-float(r['radius_interval_kw'][1])),1e-4)

    def test_complete_new_cover_secondary_bounds(self):
        p,c,s,pr,ctx=fixture(Q(1))
        r=kernel.radius(p,Q(48),Q(1,2),Q(1),Q(1,4),c,s,pr)
        count=0
        for i,(tree,h)in enumerate(zip(r['cover_trees'],ctx['models']['fixture']['holds'],strict=True)):
            for a,b in audit.cover(tree,h['left'],h['right'],24):
                self.assertLessEqual(r['first_horizon_radius_lower_kw'],audit.leaf_bound(ctx,c,i,a,b))
                count+=1
        self.assertEqual(count,r['cover_leaves'])

    def test_unique_point_count_from_partition(self):
        p,c,s,pr,ctx=fixture(Q(1))
        r=kernel.radius(p,Q(48),Q(1,2),Q(1),Q(1,4),c,s,pr)
        self.assertEqual(r['point_support_queries'],2*r['cover_leaves']+len(r['cover_trees'])-1)

    def test_selected_finite_support_containment(self):
        p,c,s,pr,ctx=fixture(Q(1))
        r=kernel.radius(p,Q(48),Q(1,2),Q(1),Q(1,4),c,s,pr)
        audit.check_support(ctx,c,record.pack(r['upper_support']))

    def test_selected_periodic_support_containment(self):
        p,c,s,pr,ctx=fixture()
        r=kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)
        audit.check_support(ctx,c,record.pack(r['upper_support']))

    def test_upper_boundary_is_not_declared_excluded(self):
        p,c,s,pr,ctx=fixture()
        r=kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)
        with self.assertRaises(ValueError):
            kernel.violation(r['radius_interval_kw'][1],r['upper_support'],p,Q(0),Q(1,4),Q(48),Q(1,2),c,s,4096)

    def test_periodic_probe_is_a_finite_witness(self):
        p,c,s,pr,ctx=fixture()
        r=kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)
        D=r['radius_interval_kw'][1]+Q(1,10000)
        w=kernel.violation(D,r['upper_support'],p,Q(0),Q(1,4),Q(48),Q(1,2),c,s,4096)
        audit.check_witness(ctx,c,record.pack(r['upper_support']),D,record.pack(w))
        self.assertLess(w['transient_error_upper_K'],w['periodic_margin_lower_K'])

    def test_finite_probe_has_one_fixed_phase(self):
        p,c,s,pr,ctx=fixture(Q(1))
        r=kernel.radius(p,Q(48),Q(1,2),Q(1),Q(1,4),c,s,pr)
        D=r['radius_interval_kw'][1]+Q(1,10000)
        w=kernel.violation(D,r['upper_support'],p,Q(1),Q(1,4),Q(48),Q(1,2),c,s,4096)
        audit.check_witness(ctx,c,record.pack(r['upper_support']),D,record.pack(w))
        self.assertEqual(w['fixed_weather_phase'],'align_finite_start_response_at_selected_time')

    def test_heat_units_scale_with_conductance(self):
        p,c,s,pr,ctx=fixture(Q(1))
        first=kernel.radius(p,Q(48),Q(1,2),Q(1),Q(1,4),c,s,pr)
        p['H']*=2
        pr['radius_width_target_kw']='1/5000'
        second=kernel.radius(p,Q(48),Q(1,2),Q(1),Q(1,4),c,s,pr)
        self.assertEqual(second['radius_interval_kw'],[2*v for v in first['radius_interval_kw']])

    def test_resolution_exhaustion_remains_unresolved(self):
        p,c,s,pr,ctx=fixture(Q(0),Q(1,2))
        pr.update(maximum_cover_depth=2,maximum_cover_leaves_per_case=8)
        r=kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,2),c,s,pr)
        self.assertEqual(r['status'],'RADIUS_WIDTH_UNRESOLVED')
        self.assertTrue(r['cover_cap_exhausted'])
        self.assertEqual(r['radius_interval_kw'][0],0)

    def test_lower_is_a_closed_comfort_certificate(self):
        p,c,s,pr,ctx=fixture()
        r=kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)
        D=float(r['radius_interval_kw'][0])
        for t in [0,1,24,48,1000]:
            e=math.exp(-t/25)
            low=20-.25*e-D/.2*(1-e)
            high=20+.25*e+D/.2*(1-e)
            self.assertGreaterEqual(low,19.5-1e-12)
            self.assertLessEqual(high,20.5+1e-12)

    def test_empty_nonnegative_case_differs_from_zero_radius(self):
        p,c,s,pr,ctx=fixture()
        p['target']=Q(21)
        with self.assertRaises(ValueError):
            kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)

    def test_positive_width_required(self):
        p,c,s,pr,ctx=fixture()
        pr['radius_width_target_kw']='0'
        with self.assertRaises(ValueError):
            kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)

    def test_arithmetic_horizon_boundary(self):
        p,c,s,pr,ctx=fixture()
        p['horizon']=Q(51)
        with self.assertRaises(ValueError):
            kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)

    def test_time_zero_is_not_divided_by_response(self):
        p,c,s,pr,ctx=fixture()
        h,starts=kernel.nominal_path(p,Q(48),Q(1,2))
        self.assertIsNone(kernel.point_upper(Q(0),h[0],starts[0],p['B'],p,Q(0),Q(1,4),record.arithmetic().gain(Q(25),Q(24))))

    def test_cover_gap_refused(self):
        with self.assertRaises(ValueError):
            audit.cover('10',Q(0),Q(1),24)

    def test_cover_trailing_tokens_refused(self):
        with self.assertRaises(ValueError):
            audit.cover('00',Q(0),Q(1),24)

    def test_cover_character_refused(self):
        with self.assertRaises(ValueError):
            audit.cover('x',Q(0),Q(1),24)

    def test_cover_depth_refused(self):
        with self.assertRaises(ValueError):
            audit.cover('100',Q(0),Q(1),0)

    def test_overstated_support_refused_by_independent_math(self):
        p,c,s,pr,ctx=fixture(Q(1))
        r=kernel.radius(p,Q(48),Q(1,2),Q(1),Q(1,4),c,s,pr)
        fake=record.pack(r['upper_support'])
        fake['threshold_interval_kw']=['0','0']
        with self.assertRaises(ValueError):
            audit.check_support(ctx,c,fake)

    def test_false_probe_margin_refused(self):
        p,c,s,pr,ctx=fixture()
        r=kernel.radius(p,Q(48),Q(1,2),Q(0),Q(1,4),c,s,pr)
        D=r['radius_interval_kw'][1]+Q(1,10000)
        w=record.pack(kernel.violation(D,r['upper_support'],p,Q(0),Q(1,4),Q(48),Q(1,2),c,s,4096))
        w['periodic_margin_lower_K']='1000'
        with self.assertRaises(ValueError):
            audit.check_witness(ctx,c,record.pack(r['upper_support']),D,w)

    def test_canonical_integer_boolean_distinction(self):
        with self.assertRaises(ValueError):
            audit.equal(False,0,'integer versus boolean')

    def test_source_metadata_admission(self):
        parent,finite,inputs,card,weather=source.accepted()
        self.assertEqual((len(parent['cases']),len(finite['cases']),len(weather)),(324,324,108))
        self.assertEqual(source.parameters(finite['cases'][0],card,inputs)['tau'],25)

    def test_one_original_case_independent_check(self):
        parent,finite,inputs,card,weather=source.accepted()
        row=finite['cases'][0]
        old=next(w for w in weather if w['case_id']==row['source_case_id']and str(w['amplitude_K'])==row['amplitude_K'])
        result=record.arithmetic(secondary=True).check_case(row,card,old,inputs)
        self.assertGreater(result['leaves'],0)

    def test_protocol_complete_scope(self):
        p=record.load(HERE/'protocol.json')
        self.assertEqual((p['cases'],p['nominal_admitted_cases'],p['nominal_refuted_cases'],p['budget_roles']),(324,22,302,1296))
        self.assertEqual(Q(p['radius_width_target_kw']),Q(1,10000))

    def test_duplicate_json_refused(self):
        with patch.object(Path,'read_bytes',return_value=b'{"x":1,"x":2}'):
            with self.assertRaises(ValueError):
                record.load('unused-test-path.json')


if __name__=='__main__':
    unittest.main()
