"""Directional heat-radius brackets with a complete finite-time cover."""

from fractions import Fraction as Q
from functools import cache
from math import gcd, lcm

from sources import kernel, need


def evaluation_period(tape,heat_period,weather_period,amplitude):
    if (tape/heat_period).denominator!=1:
        return tape
    if not amplitude:
        return heat_period
    joint = Q(lcm(heat_period.numerator,weather_period.numerator),
              gcd(heat_period.denominator,weather_period.denominator))
    need((tape/joint).denominator==1,'common period divides the source tape')
    return joint


def ratio(numerator,denominator):
    lo,hi = denominator
    need(0<lo<=hi,'positive thermal disturbance response')
    values = [n/d for n in numerator for d in (lo,hi)]
    return min(values),max(values)


def margin(side,temperature,low,high):
    a,b = temperature
    return (a-low,b-low) if side=='LOWER' else (high-b,high-a)


@cache
def phase_upper(left,right,tau,period):
    if left==0:
        return Q(1)
    e = kernel.decay(left/tau)[1]
    cosine = kernel.lib.cosine_range(left,right,period)[0]
    magnitude = 1+2*e*(1-cosine)/(1-e)**2
    gain = kernel.lib.gain(tau,period)[1]
    root = kernel.lib.root([magnitude,magnitude])[1]
    return min(Q(1),gain*root)


def bracket(plan,p):
    C,H,air,L,duty,F,target,g,heat,A,rho,W,low,high = kernel.parameters(plan)
    side = plan['side']
    tau,B,span = C/H,air+g/H,heat/H
    need(low<target-rho and target+rho<high,'strict initial interval at zero denominator')
    period = evaluation_period(F,L,W,A)
    holds,starts,nodes = kernel.nominal(C,H,air,L,duty,period,target,g,heat)
    el,eh = kernel.decay(period/tau)
    offset = kernel.lib.mul([v-target for v in nodes[-1][1]],[1/(1-el),1/(1-eh)])
    steady = []
    for t,center in nodes:
        shift = kernel.lib.mul(kernel.decay(t/tau),offset)
        steady.append(tuple(x+y for x,y in zip(center,shift,strict=True)))
    Rlo,Rhi = [A*z for z in kernel.lib.gain(tau,W)]
    m = [margin(side,T,low,high) for T in steady]
    periodic = (H*(min(x for x,_ in m)-Rhi),H*(min(y for _,y in m)-Rlo))
    best = {'kind':'PERIODIC_LIMIT','upper_kw':periodic[1]}
    leaves = len(holds)
    slack = Q(p['outward_audit_slack_kw'])
    tol = Q(p['radius_width_target_kw'])-2*slack

    @cache
    def center_fraction(t,hid):
        start,_,on = holds[hid]
        value = kernel.step(starts[hid],B+span*on,t-start,tau)
        el,eh = kernel.decay(t/tau)
        a,b = margin(side,value,low,high)
        return ratio((a-rho*eh,b-rho*el),(1-eh,1-el))

    def point(t,hid):
        nonlocal best
        if t:
            e = kernel.decay(t/tau)
            # Only the lower enclosed weather gain is needed for an upper radius.
            weather_lo = kernel.weather(t,t,tau,W,A)[0]/(1-e[0]) if A else Q(0)
            upper = H*(center_fraction(t,hid)[1]-weather_lo)
            if upper<best['upper_kw']:
                best = {'kind':'FINITE_POINT','hold_index':hid,'time_h':t,'upper_kw':upper}

    def visit(a,b,hid,depth):
        nonlocal leaves
        center = center_fraction(b,hid)[0]
        if a:
            center = min(center,center_fraction(a,hid)[0])
        coarse = H*(center-A)
        if coarse>=best['upper_kw']-tol:
            return '0',coarse
        bound = H*(center-(A*phase_upper(a,b,tau,W) if A else 0))
        if bound>=best['upper_kw']-tol:
            return '0',bound
        middle = (a+b)/2
        for t in (a,b,middle):
            point(t,hid)
        if bound>=best['upper_kw']-tol or depth>=p['maximum_cover_depth'] or leaves>=p['maximum_cover_leaves_per_job']:
            return '0',bound
        leaves += 1
        first,x = visit(a,middle,hid,depth+1)
        second,y = visit(middle,b,hid,depth+1)
        return '1'+first+second,min(x,y)

    cover = [visit(a,b,i,0) for i,(a,b,_) in enumerate(holds)]
    interval = [max(Q(0),min(periodic[0],*(v for _,v in cover))-slack),best['upper_kw']+slack]
    need(0<=interval[0]<=interval[1],'ordered joint disturbance radius')
    return {**plan,'evaluation_period_h':period,'source_holds_examined':len(holds),
            'cover_trees':[t for t,_ in cover],'cover_leaves':leaves,'radius_interval_kw':interval,
            'width_status':'ENCLOSED' if interval[1]-interval[0]<=Q(p['radius_width_target_kw']) else 'UNRESOLVED_WIDTH',
            'upper_support':best}
