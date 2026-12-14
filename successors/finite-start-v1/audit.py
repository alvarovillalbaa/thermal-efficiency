"""Independent alternating exp/sin arithmetic and literal cover verification."""
import argparse
from collections import Counter
from fractions import Fraction as F
from functools import lru_cache
from math import isqrt
import record


def round_pair(a,bits=96):
    n=2**bits;return [F(a[0].numerator*n//a[0].denominator,n),F(-((-a[1].numerator*n)//a[1].denominator),n)]


def product(a,b):
    v=[x*y for x in a for y in b];return [min(v),max(v)]


@lru_cache(maxsize=65536)
def exp_negative(x):
    assert 0<=x<=2
    if not x:return [F(1),F(1)]
    y=x/8;term=total=F(1)
    for k in range(1,41):term*=-y/k;total+=term
    other=total+term*(-y)/41;a=round_pair([other,total],112)
    for _ in range(3):a=round_pair([a[0]*a[0],a[1]*a[1]],112)
    return round_pair(a)


@lru_cache(maxsize=1)
def independent_pi():
    def arctangent(x):
        t=F(0)
        for k in range(200):t+=(-1)**k*x**(2*k+1)/(2*k+1)
        return [t,t+x**401/401]
    a,b=arctangent(F(1,2)),arctangent(F(1,3));return round_pair([4*(a[0]+b[0]),4*(a[1]+b[1])],128)


def square_root(a):
    assert a[0]>=0;s=2**112
    lo=isqrt(a[0].numerator*s*s//a[0].denominator);hi=isqrt(a[1].numerator*s*s//a[1].denominator)
    return [F(lo,s),F(hi+(F(hi,s)**2<a[1]),s)]


@lru_cache(maxsize=65536)
def half_angle_square(t,period):
    u=t/period;u-=int((u+F(1,2))//1);u=abs(u)
    if not u:return [F(0),F(0)]
    x=[p*u for p in independent_pi()];x2=[x[0]**2,x[1]**2];term=x[:];total=x[:]
    for k in range(1,28):
        term=product(term,x2);term=[v/((2*k)*(2*k+1)) for v in term]
        total=[total[0]-term[1],total[1]-term[0]] if k%2 else [total[0]+term[0],total[1]+term[1]]
    remainder=x[1]**57
    for k in range(1,58):remainder/=k
    a=[max(F(0),total[0]-remainder),min(F(1),total[1]+remainder)]
    return round_pair([a[0]**2,a[1]**2])


def sine_square_range(left,right,period):
    values=half_angle_square(left,period)+half_angle_square(right,period);half=period/2
    for k in range(int(left//half),int(right//half)+2):
        if left<=k*half<=right:values.append(F(k%2))
    return [min(values),max(values)]


def response_radius(left,right,tau,period,amplitude):
    if amplitude==0 or right==0:return [F(0),F(0)]
    e=[exp_negative(right/tau)[0],exp_negative(left/tau)[1]];s=sine_square_range(left,right,period)
    b=[2*p*tau/period for p in independent_pi()];G=square_root([1/(1+b[1]**2),1/(1+b[0]**2)])
    tail=product([4*v for v in e],s);norm=square_root([(1-e[1])**2+tail[0],(1-e[0])**2+tail[1]])
    return [amplitude*v for v in product(G,norm)]


def affine_map(start,equilibrium,elapsed,tau):
    a=product([v-equilibrium for v in start],exp_negative(elapsed/tau))
    return round_pair([equilibrium+a[0],equilibrium+a[1]])


def holds(period,duty,horizon):
    result=[];k=0
    while k*period<horizon:
        for on,left,right in [(True,k*period,k*period+duty*period),(False,k*period+duty*period,(k+1)*period)]:
            if left<horizon:result.append({'left':left,'right':min(right,horizon),'on':on})
        k+=1
    assert len(result)<=4096;return result


def read_cover(tree,left,right,depth=0):
    if not tree or set(tree)-{'0','1'}:raise ValueError('literal binary cover')
    i=0;leaves=[]
    def visit(a,b,level):
        nonlocal i
        if i>=len(tree) or level>12:raise ValueError('complete bounded cover')
        c=tree[i];i+=1
        if c=='0':leaves.append((a,b));return
        mid=(a+b)/2;visit(a,mid,level+1);visit(mid,b,level+1)
    visit(left,right,depth)
    if i!=len(tree):raise ValueError('no trailing cover nodes')
    assert leaves[0][0]==left and leaves[-1][1]==right and all(a[1]==b[0] for a,b in zip(leaves,leaves[1:]))
    return leaves


def check_case(row,source,old,inputs):
    C,H,Qheat,g=map(F,[source[k] for k in ['C_kwh_K','H_kw_K','hp_on_heat_kw','internal_gain_kw']]);tau=C/H
    target=F(source['target_c']);low,high=map(F,source['comfort_c']);air=F(old['air_c']);B=air+g/H;span=Qheat/H;duty=(target-B)/span
    L=max(F(old['minimum_on_h'])/duty,F(old['minimum_off_h'])/(1-duty));horizon=F(inputs['horizon_h']);weather_period=F(inputs['weather_period_h'])
    A=F(old['amplitude_K']);rho=F(row['initial_half_width_K']);assert str(rho) in inputs['initial_half_width_K']
    expected={'source_case_id':old['case_id'],'air_c':air,'amplitude_K':A,'initial_temperature_c':[target-rho,target+rho],
        'minimum_on_h':old['minimum_on_h'],'minimum_off_h':old['minimum_off_h'],'period_h':L,'duty':duty,'steady_status':old['status']}
    for k,v in expected.items():assert row[k]==record.pack(v),k
    assert row['case_id']==old['case_id']+':A:'+str(A)+':rho:'+str(rho)
    schedule=holds(L,duty,horizon);assert len(schedule)==row['scheduled_holds'];start=[target,target];leaf_count=0
    if row['status']=='CERTIFIED_ALL_PHASES':
        assert len(row['cover_trees'])==len(schedule);reported=list(map(F,row['certified_all_time_temperature_range_c']))
        assert low<=reported[0]<=target-rho<=target+rho<=reported[1]<=high
    else:assert row['status'] in ['VIOLATION_WITNESS','UNRESOLVED'] and 0<=row['hold_index']<len(schedule)
    for i,hold in enumerate(schedule):
        eq=B+(span if hold['on'] else 0);left=hold['left'];right=hold['right']
        if row['status']=='CERTIFIED_ALL_PHASES':
            for a,b in read_cover(row['cover_trees'][i],left,right):
                n0=affine_map(start,eq,a-left,tau);n1=affine_map(start,eq,b-left,tau)
                radius=response_radius(a,b,tau,weather_period,A);transient=rho*exp_negative(a/tau)[1]
                bounds=[min(n0[0],n1[0])-transient-radius[1],max(n0[1],n1[1])+transient+radius[1]]
                assert reported[0]<=bounds[0]<=bounds[1]<=reported[1];leaf_count+=1
        elif i==row['hold_index']:
            if row['status']=='VIOLATION_WITNESS':
                w=row['witness'];t=F(w['time_h']);assert left<=t<=right
                n=affine_map(start,eq,t-left,tau);e=exp_negative(t/tau);R=response_radius(t,t,tau,weather_period,A)
                lower=[n[0]-rho*e[1]-R[1],n[1]-rho*e[0]-R[0]];upper=[n[0]+rho*e[0]+R[0],n[1]+rho*e[1]+R[1]]
                for label,value in [('lower_phase_envelope_c',lower),('upper_phase_envelope_c',upper)]:
                    given=list(map(F,w[label]));assert given[0]<=value[0]<=value[1]<=given[1]
                assert F(w['lower_phase_envelope_c'][1])<low or F(w['upper_phase_envelope_c'][0])>high
            else:
                a,b=map(F,row['unresolved_time_interval_h']);assert left<=a<b<=right and (b-a)==(right-left)/2**12
            return {'leaves':0,'witnesses':int(row['status']=='VIOLATION_WITNESS'),'holds':0}
        start=affine_map(start,eq,right-left,tau)
    assert leaf_count==row['continuous_cover_leaves'] and row['evaluated_point_queries']==3*(2*leaf_count-len(schedule))
    terminal=list(map(F,row['nominal_terminal_temperature_c']));assert terminal[0]<=start[0]<=start[1]<=terminal[1]
    return {'leaves':leaf_count,'witnesses':0,'holds':len(schedule)}


def verify(study,pin):
    protocol=record.checked(pin);inputs=record.load(record.HERE/'inputs.json');source=record.load(record.OWNER/inputs['source_inputs'])
    old=record.load(record.OWNER/inputs['source_weather_study']);lookup={(c['case_id'],str(c['amplitude_K'])):c for c in old['cases']}
    assert len(study['cases'])==protocol['cases']==324 and len({r['case_id'] for r in study['cases']})==324
    expected={(c['case_id'],str(c['amplitude_K']),rho) for c in old['cases'] for rho in inputs['initial_half_width_K']}
    assert {(r['source_case_id'],r['amplitude_K'],r['initial_half_width_K']) for r in study['cases']}==expected
    stats=[check_case(row,source,lookup[row['source_case_id'],row['amplitude_K']],inputs) for row in study['cases']]
    summaries=[]
    for A in inputs['outdoor_amplitude_K']:
        for rho in inputs['initial_half_width_K']:
            rows=[r for r in study['cases'] if r['amplitude_K']==A and r['initial_half_width_K']==rho]
            summaries.append({'amplitude_K':A,'initial_half_width_K':rho,'cases':len(rows),'statuses':dict(Counter(r['status'] for r in rows)),
                'steady_feasible_but_start_violates':sum(r['steady_status']=='FEASIBLE' and r['status']=='VIOLATION_WITNESS' for r in rows),
                'steady_infeasible_but_finite_start_certified':sum(r['steady_status']=='INFEASIBLE' and r['status']=='CERTIFIED_ALL_PHASES' for r in rows)})
    counts={'cases':324,'source_weather_cases':108,'dwell_pairs':27,'summaries':12,'statuses':dict(Counter(r['status'] for r in study['cases'])),
        'continuous_cover_leaves':sum(v['leaves'] for v in stats),'certified_scheduled_holds':sum(v['holds'] for v in stats)}
    assert study['counts']==counts and study['summaries']==summaries and study['version']==record.VERSION and study['status']=='PASS'
    assert study['freeze_sha256']==pin and study['source_binding_sha256']==record.sha(record.HERE/'source-binding.json')
    for k in ['physical_validation','infinite_horizon_certified','initial_band_is_measured_uncertainty','period_optimized','finite_horizon_inventory_matching','electricity_or_savings_evaluated','new_downstream_offer_admission']:assert study[k] is False,k
    assert study['new_measurements']==0 and study['operating_authority']=='none'
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'study_sha256':record.sha(record.HERE/'results/study.json'),'counts':counts,
        'continuous_leaf_intervals_rebuilt':sum(v['leaves'] for v in stats),'violation_points_rebuilt':sum(v['witnesses'] for v in stats),
        'primary_kernel_or_study_imported':False,'shared_written_ODE_and_norm_identity':True,'independent_physical_validation':False,
        'arithmetic':'Separate negative exponential/squaring,alternate pi,half-angle sine,cycle-index schedule and literal prefix-tree partitions;all comparisons rational.'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args()
    assert record.sha(record.HERE/'results/study.json')==a.study_sha256;obj=verify(record.load(record.HERE/'results/study.json'),a.freeze_sha256);path=record.HERE/'results/audit.json'
    if a.mode=='capture':record.write(path,obj)
    elif record.sha(path)!=a.audit_sha256 or path.read_bytes()!=record.encoded(obj):raise ValueError('exact audit replay')
    print({'status':'PASS','mode':a.mode,'sha256':record.sha(path),'counts':obj['counts']})
