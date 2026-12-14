"""Rational continuous covers of zero-initial weather response and held heat."""
from fractions import Fraction as Q
from functools import lru_cache
from math import isqrt


def out(a,bits=64):
    s=2**bits;return [Q(a[0].numerator*s//a[0].denominator,s),Q(-((-a[1].numerator*s)//a[1].denominator),s)]


def mul(a,b):
    v=[x*y for x in a for y in b];return [min(v),max(v)]


@lru_cache(maxsize=65536)
def decay(x):
    if not 0<=x<=2:raise ValueError('bounded nonnegative decay argument')
    if x==0:return [Q(1),Q(1)]
    y=x/16;term=total=Q(1)
    for k in range(1,21):term*=y/k;total+=term
    tail=term*y/21/(1-y/22);a=out([1/(total+tail),1/total],84)
    for _ in range(4):a=out([a[0]**2,a[1]**2],84)
    return out(a)


@lru_cache(maxsize=1)
def pi_bounds():
    def atan(x):
        s=sum(((-1)**k*x**(2*k+1)/Q(2*k+1) for k in range(48)),Q(0));t=s+x**97/Q(97)
        return [s,t]
    a,b=atan(Q(1,5)),atan(Q(1,239));return out([16*a[0]-4*b[1],16*a[1]-4*b[0]],112)


def root(a,bits=84):
    if a[0]<0:raise ValueError('nonnegative root interval')
    scale=2**bits;v=[]
    for x in a:
        n=isqrt(x.numerator*scale**2//x.denominator);v.append((n,x))
    return [Q(v[0][0],scale),Q(v[1][0]+(Q(v[1][0],scale)**2<v[1][1]),scale)]


@lru_cache(maxsize=65536)
def cosine(t,period):
    if period<=0:raise ValueError('positive weather period')
    u=t/period;u-=int((u+Q(1,2))//1)
    if u==0:return [Q(1),Q(1)]
    x=mul([2*u]*2,pi_bounds());squared=mul(x,x) if x[0]>=0 or x[1]<=0 else [Q(0),max(x[0]**2,x[1]**2)]
    if x[1]<=0:squared=[x[1]**2,x[0]**2]
    term=[Q(1),Q(1)];total=[Q(1),Q(1)]
    for k in range(1,24):
        term=mul(term,squared);term=[v/((2*k-1)*(2*k)) for v in term]
        total=[total[0]-term[1],total[1]-term[0]] if k%2 else [total[0]+term[0],total[1]+term[1]]
    bound=max(abs(x[0]),abs(x[1]))**48
    for k in range(1,49):bound/=k
    a=out([total[0]-bound,total[1]+bound]);return [max(Q(-1),a[0]),min(Q(1),a[1])]


def cosine_range(left,right,period):
    if not 0<=left<=right:raise ValueError('ordered nonnegative time')
    values=cosine(left,period)+cosine(right,period)
    half=period/2
    for k in range(int(left//half),int(right//half)+2):
        if left<=k*half<=right:values.append(Q((-1)**k))
    return [min(values),max(values)]


def gain(tau,period):
    if min(tau,period)<=0:raise ValueError('positive time constants')
    b=[2*p*tau/period for p in pi_bounds()]
    return root([1/(1+b[1]**2),1/(1+b[0]**2)])


def weather(left,right,tau,period,A,G):
    if A<0:raise ValueError('nonnegative amplitude')
    if A==0 or right==0:return [Q(0),Q(0)]
    e=[decay(right/tau)[0],decay(left/tau)[1]];c=cosine_range(left,right,period)
    extra=mul([2*v for v in e],[1-c[1],1-c[0]])
    square=[(1-e[1])**2+extra[0],(1-e[0])**2+extra[1]]
    return out([A*v for v in mul(G,root(square))])


def step(initial,eq,duration,tau):
    d=decay(duration/tau);a=mul([v-eq for v in initial],d);return out([eq+a[0],eq+a[1]])


def schedule(L,d,horizon):
    if not L>0 or not 0<d<1 or horizon<=0:raise ValueError('positive schedule and interior duty')
    rows=[];t=Q(0);k=0
    while t<horizon:
        on=k%2==0;end=min(horizon,t+(d if on else 1-d)*L)
        if len(rows)>=4096:raise ValueError('schedule cap')
        rows.append({'index':k,'left_h':t,'right_h':end,'on':on});t=end;k+=1
    return rows


def point(t,hold,start,eq,p,A,rho,G):
    n=step(start,eq,t-hold['left_h'],p['tau']);e=decay(t/p['tau']);r=weather(t,t,p['tau'],p['period'],A,G)
    low=[n[0]-rho*e[1]-r[1],n[1]-rho*e[0]-r[0]]
    high=[n[0]+rho*e[0]+r[0],n[1]+rho*e[1]+r[1]]
    return {'time_h':t,'lower_phase_envelope_c':out(low,40),'upper_phase_envelope_c':out(high,40)}


def range_bound(left,right,hold,start,eq,p,A,rho,G):
    a=step(start,eq,left-hold['left_h'],p['tau']);b=step(start,eq,right-hold['left_h'],p['tau'])
    e=decay(left/p['tau']);r=weather(left,right,p['tau'],p['period'],A,G)
    return out([min(a[0],b[0])-rho*e[1]-r[1],max(a[1],b[1])+rho*e[1]+r[1]],40)


def certify(p,L,d,A,rho,protocol):
    if rho<0 or p['target']-rho<p['low'] or p['target']+rho>p['high']:raise ValueError('initial band inside comfort')
    if p['horizon']/p['tau']>2:raise ValueError('registered decay domain')
    holds=schedule(L,d,p['horizon']);G=gain(p['tau'],p['period']);start=[p['target']]*2
    trees=[];leaves=0;points=0;global_bounds=[p['target']-rho,p['target']+rho]
    def cover(left,right,hold,start,eq,depth):
        nonlocal leaves,points,global_bounds
        for t in [left,right,(left+right)/2]:
            w=point(t,hold,start,eq,p,A,rho,G);points+=1
            if w['lower_phase_envelope_c'][1]<p['low'] or w['upper_phase_envelope_c'][0]>p['high']:
                return '',{'status':'VIOLATION_WITNESS','witness':w,'hold_index':hold['index']}
        bounds=range_bound(left,right,hold,start,eq,p,A,rho,G)
        if bounds[0]>=p['low'] and bounds[1]<=p['high']:
            leaves+=1;global_bounds=[min(global_bounds[0],bounds[0]),max(global_bounds[1],bounds[1])];return '0',None
        if depth>=protocol['maximum_cover_depth']:
            return '',{'status':'UNRESOLVED','unresolved_time_interval_h':[left,right],'hold_index':hold['index']}
        mid=(left+right)/2;a,stop=cover(left,mid,hold,start,eq,depth+1)
        if stop:return '',stop
        b,stop=cover(mid,right,hold,start,eq,depth+1)
        return ('1'+a+b,None) if stop is None else ('',stop)
    for hold in holds:
        eq=p['B']+(p['span'] if hold['on'] else 0)
        tree,stop=cover(hold['left_h'],hold['right_h'],hold,start,eq,0)
        if stop:return dict(stop,scheduled_holds=len(holds))
        trees.append(tree);start=step(start,eq,hold['right_h']-hold['left_h'],p['tau'])
    return {'status':'CERTIFIED_ALL_PHASES','scheduled_holds':len(holds),'cover_trees':trees,'continuous_cover_leaves':leaves,
        'certified_all_time_temperature_range_c':global_bounds,'nominal_terminal_temperature_c':out(start,40),'evaluated_point_queries':points}
