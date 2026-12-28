"""Audit each carried time cell with alternating exponentials and half-angle bounds."""

from fractions import Fraction as Q
from functools import cache
from math import lcm

from sources import independent as alt, need, record
from study import assemble


@cache
def weather_cap(a,b,tau,period):
    if not a:
        return Q(1)
    _,e = alt.decay(a/tau)
    _,sine = alt.lib.sine_square_range(a,b,period)
    root_arg = 1+4*e*sine/(1-e)**2
    return min(Q(1),alt.lib.square_root([root_arg,root_arg])[1]*alt.gain(tau,period)[1])


def check_job(job,plan,p):
    need(all(job[k]==v for k,v in plan.items()),'same directed critical plant')
    C,H,air,L,duty,F,T0,g,heat,A,rho,W,low,high = alt.parameters(plan)
    need(low<T0-rho and T0+rho<high,'strict initial comfort')
    tick = lcm(L.denominator,W.denominator)
    combined = Q(lcm(int(tick*L),int(tick*W)),tick)
    period = F if (F/L).denominator!=1 else (combined if A else L)
    need((F/period).denominator==1 and job['evaluation_period_h']==period,'independent period reduction')
    holds,starts,nodes = alt.paths(C,H,air,L,duty,period,T0,g,heat)
    side = job['side']
    tau,B,span = C/H,air+g/H,heat/H
    lo,hi = job['radius_interval_kw']
    need(0<=lo<=hi and len(holds)==job['source_holds_examined']==len(job['cover_trees']),'ordered radius and complete holds')

    @cache
    def fraction(t,hid):
        start,_,on = holds[hid]
        a,b = alt.step(starts[hid],B+span*on,t-start,tau)
        da,db = alt.decay(t/tau)
        m,n = (a-low,b-low) if side=='LOWER' else (high-b,high-a)
        all_terms = [(v-rho*e)/(1-decay) for v,e in ((m,db),(n,da)) for decay in (da,db)]
        return min(all_terms),max(all_terms)

    count = 0
    for hid,(left,right,_) in enumerate(holds):
        for a,b in alt.leaves(job['cover_trees'][hid],left,right,p['maximum_cover_depth']):
            center = min(fraction(a,hid)[0],fraction(b,hid)[0]) if a else fraction(b,hid)[0]
            if lo:
                bound = H*(center-A)
                if bound<lo and A:
                    bound = H*(center-A*weather_cap(a,b,tau,W))
                need(bound>=lo,'independent continuous leaf radius')
            count += 1
    need(count==job['cover_leaves'] and count<=p['maximum_cover_leaves_per_job'],'complete carried geometric cells')
    lower,upper = zip(*(v for _,v in nodes),strict=True)
    room = (min(lower)-low,min(upper)-low) if side=='LOWER' else (high-max(upper),high-max(lower))
    g_lo,g_hi = alt.gain(tau,W)
    interval = H*(room[0]-A*g_hi),H*(room[1]-A*g_lo)
    need(max(Q(0),interval[0])>=lo,'independently bounded periodic lower')
    support = job['upper_support']
    if support['kind']=='PERIODIC_LIMIT':
        upper_support = interval[1]
    else:
        need(support['kind']=='FINITE_POINT','finite or periodic witness')
        i,t = support['hold_index'],support['time_h']
        a,b,_ = holds[i]
        need(a<=t<=b and t>0,'actual time for fixed phase counterexample')
        weather = alt.weather(t,t,tau,W,A)[0]
        upper_support = H*(fraction(t,i)[1]-weather/(1-alt.decay(t/tau)[0]))
    need(upper_support<=hi and support['upper_kw']<=hi,'audited upper radius support')
    expected = 'ENCLOSED' if hi-lo<=Q(p['radius_width_target_kw']) else 'UNRESOLVED_WIDTH'
    need(job['width_status']==expected,'honest interval width')
    return count


def audit(data,result,plans,links,p):
    count = sum(check_job(job,plan,p) for job,plan in zip(result['jobs'],plans,strict=True))
    roles,counts = assemble(data,result['jobs'],links,p)
    need(roles==result['roles'] and counts==result['counts'] and count==counts['directional_cover_leaves'],
         'complete independently checked role and budget intersections')
    return {'status':'PASS','counts':counts,'freeze_sha256':result['freeze_sha256'],
            'independent_directional_certificates':len(plans),'all_continuous_cells_checked':count,
            'physical_validation':False}
