"""Directed absolute temperature margins for the unchanged critical plants."""

from fractions import Fraction as Q
from functools import cache
from math import lcm

from exchange_source import evaluation_period, independent, kernel, need


def directed_margin(side, box, floor, ceiling):
    lo,hi = box
    return (lo-floor,hi-floor) if side=='LOWER' else (ceiling-hi,ceiling-lo)


def conditions(plan,p):
    C,H,air,L,duty,F,target,g,heat,A,rho,W,lo,hi = kernel.parameters(plan)
    sign = -1 if plan['side']=='LOWER' else 1
    return C,H,air,L,duty,F,target+sign*rho,g+sign*Q(p['net_heat_error_kw']),heat,A,W,lo,hi


def primary_path(plan,p):
    C,H,air,L,duty,F,initial,g,heat,A,W,lo,hi = conditions(plan,p)
    period = evaluation_period(F,L,W,A)
    tau = C/H
    holds,starts,nodes = kernel.nominal(C,H,air,L,duty,period,initial,g,heat)
    e0,e1 = kernel.decay(period/tau)
    shift = kernel.lib.mul([x-initial for x in nodes[-1][1]],[1/(1-e0),1/(1-e1)])
    endpoints = []
    for t,y in nodes:
        transient = kernel.lib.mul(kernel.decay(t/tau),shift)
        endpoints.append(tuple(a+b for a,b in zip(y,transient,strict=True)))
    G = kernel.lib.gain(tau,W)
    periodic = periodic_margin(plan['side'],endpoints,lo,hi,[A*x for x in G])
    return (C,H,air+g/H,heat/H,A,W,lo,hi,period),holds,starts,periodic


def audit_path(plan,p):
    C,H,air,L,duty,F,initial,g,heat,A,W,lo,hi = conditions(plan,p)
    unit = lcm(L.denominator,W.denominator)
    joint = Q(lcm(int(unit*L),int(unit*W)),unit)
    period = F if (F/L).denominator!=1 else joint if A else L
    need((F/period).denominator==1,'independent period divides source tape')
    holds,starts,nodes = independent.paths(C,H,air,L,duty,period,initial,g,heat)
    G = independent.gain(C/H,W)
    periodic = periodic_margin(plan['side'],[y for _,y in nodes],lo,hi,[A*x for x in G])
    return (C,H,air+g/H,heat/H,A,W,lo,hi,period),holds,starts,periodic


def periodic_margin(side,endpoints,lo,hi,amplitude):
    values = [directed_margin(side,pair,lo,hi) for pair in endpoints]
    return [min(v[0] for v in values)-amplitude[1],min(v[1] for v in values)-amplitude[0]]


def margin_bracket(plan,p):
    (C,H,B,span,A,W,lo,hi,F),holds,starts,periodic = primary_path(plan,p)
    tau = C/H
    D = Q(p['net_heat_error_kw'])
    excess = (Q(plan['parent_radius_lower_kw'])-D)/H
    width = Q(p['temperature_margin_width_K'])
    slack = Q(1,10**9)
    best = {'kind':'PERIODIC','upper_K':periodic[1]}
    leaves = len(holds)

    @cache
    def center(t,index):
        left,_,on = holds[index]
        y = kernel.step(starts[index],B+span*on,t-left,tau)
        return directed_margin(plan['side'],y,lo,hi)

    def test(t,index):
        nonlocal best
        bound = center(t,index)[1]-kernel.weather(t,t,tau,W,A)[0]
        if bound<best['upper_K']:
            best = {'kind':'FINITE','upper_K':bound,'hold_index':index,'time_h':t}

    def visit(a,b,index,depth):
        nonlocal leaves
        thermal = min(center(a,index)[0],center(b,index)[0])-kernel.weather(a,b,tau,W,A)[1]
        inherited = excess*(1-kernel.decay(a/tau)[1])
        bound = max(thermal,inherited)
        if bound>slack and bound>=best['upper_K']-width+2*slack:
            return '0',bound
        middle = (a+b)/2
        for t in (a,b,middle):
            test(t,index)
        if ((bound>slack and bound>=best['upper_K']-width+2*slack) or
            depth>=p['maximum_cover_depth'] or leaves>=p['maximum_leaves_per_job']):
            return '0',bound
        leaves += 1
        l,x = visit(a,middle,index,depth+1)
        r,y = visit(middle,b,index,depth+1)
        return '1'+l+r,min(x,y)

    cover = [visit(a,b,i,0) for i,(a,b,_) in enumerate(holds)]
    lower = min(periodic[0],*(v for _,v in cover))-slack
    upper = best['upper_K']+slack
    need(0<lower<=upper,'positive absolute margin after combining with accepted prior radius')
    return {'job_id':plan['job_id'],'evaluation_period_h':F,'cover_trees':[t for t,_ in cover],
            'cover_leaves':leaves,'margin_interval_K':[lower,upper],'support':best,
            'width_status':'ENCLOSED' if upper-lower<=width else 'RESOURCE_LIMITED_WIDTH'}


def periodic_upper(plan,p):
    state,_,_,bounds = primary_path(plan,p)
    return {'job_id':plan['job_id'],'evaluation_period_h':state[-1],
            'margin_interval_K':[bounds[0]-Q(1,10**9),bounds[1]+Q(1,10**9)]}


def verify_margin(card,plan,p):
    (C,H,B,span,A,W,lo,hi,F),holds,starts,periodic = audit_path(plan,p)
    need(F==card['evaluation_period_h'] and len(holds)==len(card['cover_trees']),'independent exhaustive period')
    tau = C/H
    D = Q(p['net_heat_error_kw'])
    excess = (Q(plan['parent_radius_lower_kw'])-D)/H
    lower,upper = card['margin_interval_K']

    @cache
    def at(t,i):
        left,_,on = holds[i]
        return directed_margin(plan['side'],independent.step(starts[i],B+span*on,t-left,tau),lo,hi)

    count = 0
    for i,(first,last,_) in enumerate(holds):
        for a,b in independent.leaves(card['cover_trees'][i],first,last,p['maximum_cover_depth']):
            m = min(at(a,i)[0],at(b,i)[0])-independent.weather(a,b,tau,W,A)[1]
            inherited = excess*(1-independent.decay(a/tau)[1])
            need(max(m,inherited)>=lower>0,'checked directed temperature reserve over the leaf')
            count += 1
    need(card['cover_leaves']==count<=p['maximum_leaves_per_job'] and periodic[0]>=lower,
         'complete weather cover and periodic reserve')
    support = card['support']
    if support['kind']=='FINITE':
        i,t = support['hold_index'],support['time_h']
        need(holds[i][0]<=t<=holds[i][1],'support time falls on an actual hold')
        reference = at(t,i)[1]-independent.weather(t,t,tau,W,A)[0]
    else:
        need(support['kind']=='PERIODIC','known support regime')
        reference = periodic[1]
    need(lower<=upper and reference<=upper,'independently directed margin ceiling')
    return count


def verify_periodic(card,plan,p):
    state,_,_,bounds = audit_path(plan,p)
    lo,hi = card['margin_interval_K']
    need(state[-1]==card['evaluation_period_h'] and lo<=bounds[0]<=bounds[1]<=hi,
         'periodic limit recomputed with alternating arithmetic')
