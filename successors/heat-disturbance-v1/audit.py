"""Independent support/certificate checks, without adaptive radius discovery."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import json
import sys
import record
import source


def need(ok,why):
    if not ok:
        raise ValueError(why)


def equal(actual,expected,why):
    need(record.encoded(actual)==record.encoded(expected),why)


def contains(outer,inner,why):
    need(type(outer)is list and len(outer)==2,why+':shape')
    a,b=map(Q,outer)
    c,d=map(Q,inner)
    need(a<=c<=d<=b,why)


def cover(tree,left,right,maximum_depth):
    need(type(tree)is str and tree and not set(tree)-{'0','1'},'literal complete cover')
    index=0
    leaves=[]
    def visit(a,b,depth):
        nonlocal index
        need(index<len(tree)and depth<=maximum_depth,'bounded complete cover')
        ch=tree[index]
        index+=1
        if ch=='0':
            leaves.append((a,b))
        else:
            mid=(a+b)/2
            visit(a,mid,depth+1)
            visit(mid,b,depth+1)
    visit(left,right,0)
    need(index==len(tree),'no trailing cover nodes')
    need(leaves[0][0]==left and leaves[-1][1]==right and all(a[1]==b[0]for a,b in zip(leaves,leaves[1:])),'whole hold covered')
    return leaves


def prepare(pin):
    protocol=record.checked(pin)
    need(not any(n in sys.modules for n in ['kernel','study']),'new primary imported')
    parent,finite,inputs,card,weather=source.accepted()
    lib=record.arithmetic(secondary=True)
    weather_by={(w['case_id'],str(w['amplitude_K'])):w for w in weather}
    stats=[lib.check_case(r,card,weather_by[r['source_case_id'],r['amplitude_K']],inputs)for r in finite['cases']]
    finite_by={r['case_id']:r for r in finite['cases']}
    models={}
    endpoint_count=0
    for sid,schedule in parent['schedules'].items():
        sample=next(f for f in finite['cases']if f['source_case_id']==sid)
        p=source.parameters(sample,card,inputs)
        holds=lib.holds(Q(sample['period_h']),Q(sample['duty']),p['horizon'])
        start=[p['target']]*2
        starts=[]
        for h in holds:
            starts.append(start)
            start=lib.affine_map(start,p['B']+p['span']*h['on'],h['right']-h['left'],p['tau'])
        alpha=lib.exp_negative(p['horizon']/p['tau'])
        denominator=[1-alpha[1],1-alpha[0]]
        center=lib.product([v-p['target']for v in start],[1/denominator[1],1/denominator[0]])
        contains(schedule['contraction'],alpha,'old contraction')
        contains(schedule['closing_center_offset_K'],center,'old center')
        current=[p['target']+v for v in center]
        nodes=[(Q(0),current)]
        for h in holds:
            current=lib.affine_map(current,p['B']+p['span']*h['on'],h['right']-h['left'],p['tau'])
            nodes.append((h['right'],current))
        need(len(nodes)==len(schedule['closed_base_nodes']),'all periodic endpoints')
        for given,(t,v)in zip(schedule['closed_base_nodes'],nodes,strict=True):
            need(Q(given[0])==t,'periodic endpoint time')
            contains(given[1],v,'direct periodic endpoint')
            endpoint_count+=1
        models[sid]={'p':p,'holds':holds,'starts':starts,'nodes':nodes,'alpha':alpha,'center':center,'schedule':schedule}
    need((sum(v['leaves']for v in stats),sum(v['witnesses']for v in stats),endpoint_count)==(7470,302,2651),'complete source proof work')
    return {'pin':pin,'protocol':protocol,'parent':parent,'finite':finite_by,'models':models,'lib':lib,
        'old_cover_leaves':7470,'old_violations':302,'old_periodic_endpoints':endpoint_count,'leaf_cache':{}}


def weather_radius(ctx,p,A,left,right):
    return ctx['lib'].response_radius(left,right,p['tau'],p['period'],A)


def leaf_bound(ctx,case,hid,left,right):
    key=(case['case_id'],hid,left,right)
    if key in ctx['leaf_cache']:
        return ctx['leaf_cache'][key]
    model=ctx['models'][case['source_case_id']]
    p,holds,starts=model['p'],model['holds'],model['starts']
    lib=ctx['lib']
    h=holds[hid]
    eq=p['B']+p['span']*h['on']
    a,b=[lib.affine_map(starts[hid],eq,t-h['left'],p['tau'])for t in [left,right]]
    R=weather_radius(ctx,p,Q(case['amplitude_K']),left,right)
    transient=Q(case['initial_half_width_K'])*lib.exp_negative(left/p['tau'])[1]
    margin=min(min(a[0],b[0])-transient-R[1]-p['low'],p['high']-max(a[1],b[1])-transient-R[1])
    answer=p['H']*max(Q(0),margin)/(1-lib.exp_negative(right/p['tau'])[0])
    ctx['leaf_cache'][key]=answer
    return answer


def point_margins(ctx,case,hid,t):
    model=ctx['models'][case['source_case_id']]
    p=model['p']
    h=model['holds'][hid]
    lib=ctx['lib']
    need(h['left']<=t<=h['right']and t>0,'positive support time inside hold')
    nominal=lib.affine_map(model['starts'][hid],p['B']+p['span']*h['on'],t-h['left'],p['tau'])
    e=lib.exp_negative(t/p['tau'])
    R=weather_radius(ctx,p,Q(case['amplitude_K']),t,t)
    rho=Q(case['initial_half_width_K'])
    return {'LOWER':[nominal[0]-rho*e[1]-R[1]-p['low'],nominal[1]-rho*e[0]-R[0]-p['low']],
        'UPPER':[p['high']-nominal[1]-rho*e[1]-R[1],p['high']-nominal[0]-rho*e[0]-R[0]]},e


def periodic_details(ctx,case):
    model=ctx['models'][case['source_case_id']]
    p=model['p']
    lib=ctx['lib']
    pi=lib.independent_pi()
    b=[2*v*p['tau']/p['period']for v in pi]
    gain=lib.square_root([1/(1+b[1]**2),1/(1+b[0]**2)])
    R=[Q(case['amplitude_K'])*v for v in gain]
    low=[min(v[i]for t,v in model['nodes'])-R[1-i]for i in [0,1]]
    high=[max(v[i]for t,v in model['nodes'])+R[i]for i in [0,1]]
    contains(case['weather_radius_K'],R,'old weather radius')
    contains(case['periodic_temperature_min_c'],low,'old periodic min')
    contains(case['periodic_temperature_max_c'],high,'old periodic max')
    return R,low,high


def check_support(ctx,case,support):
    p=ctx['models'][case['source_case_id']]['p']
    side=support['side']
    need(side in ['LOWER','UPPER'],'support side')
    if support['kind']=='FINITE_POINT':
        need(set(support)=={'kind','hold_index','time_h','side','threshold_interval_kw'},'finite support schema')
        hid=support['hold_index']
        need(type(hid)is int and 0<=hid<len(ctx['models'][case['source_case_id']]['holds']),'support hold')
        margins,e=point_margins(ctx,case,hid,Q(support['time_h']))
        m=margins[side]
        interval=[p['H']*max(Q(0),m[0])/(1-e[0]),p['H']*m[1]/(1-e[1])]
    else:
        need(support['kind']=='PERIODIC_LIMIT'and set(support)=={'kind','endpoint_index','time_h','side','threshold_interval_kw'},'periodic support schema')
        model=ctx['models'][case['source_case_id']]
        idx=support['endpoint_index']
        need(type(idx)is int and 0<=idx<len(model['nodes']),'endpoint index')
        t,v=model['nodes'][idx]
        need(Q(support['time_h'])==t,'support endpoint time')
        R,_,_=periodic_details(ctx,case)
        m=[v[0]-R[1]-p['low'],v[1]-R[0]-p['low']]if side=='LOWER'else [p['high']-v[1]-R[1],p['high']-v[0]-R[0]]
        interval=[p['H']*x for x in m]
    contains(support['threshold_interval_kw'],interval,'selected threshold support')


def check_witness(ctx,case,support,probe,witness):
    D=Q(probe)
    need(D>Q(support['threshold_interval_kw'][1]),'strict upper-support exclusion')
    model=ctx['models'][case['source_case_id']]
    p=model['p']
    side=support['side']
    lib=ctx['lib']
    if support['kind']=='FINITE_POINT':
        scalar={'kind':'FINITE_POINT','time_h':support['time_h'],'side':side,
            'constant_disturbance_kw':-D if side=='LOWER'else D,
            'initial_offset_K':-Q(case['initial_half_width_K'])if side=='LOWER'else Q(case['initial_half_width_K']),
            'fixed_weather_phase':'align_finite_start_response_at_selected_time','minimum_violation_time_claimed':False}
        need(set(witness)==set(scalar)|{'violation_margin_lower_K'},'finite witness schema')
        for k,v in scalar.items():
            equal(witness[k],v,'finite witness scalar:'+k)
        margins,e=point_margins(ctx,case,support['hold_index'],Q(support['time_h']))
        strict_margin=-margins[side][1]+D/p['H']*(1-e[1])
        need(0<Q(witness['violation_margin_lower_K'])<=strict_margin,'strict finite violation')
    else:
        need(set(witness)=={'kind','endpoint_index','offset_time_h','cycle_count','time_h','side','constant_disturbance_kw','initial_offset_K',
            'fixed_weather_phase','periodic_margin_lower_K','initial_difference_upper_K','transient_error_upper_K','minimum_violation_time_claimed'},'periodic witness schema')
        n=witness['cycle_count']
        need(type(n)is int and 0<n<=ctx['protocol']['maximum_constructive_cycles'],'constructive finite cycles')
        idx=support['endpoint_index']
        t,v=model['nodes'][idx]
        scalar={'kind':'PERIODIC_LIMIT_TO_FINITE_POINT','endpoint_index':idx,'offset_time_h':t,'cycle_count':n,'time_h':n*p['horizon']+t,
            'side':side,'constant_disturbance_kw':-D if side=='LOWER'else D,'initial_offset_K':Q(0),
            'fixed_weather_phase':'align_periodic_response_at_selected_endpoint','minimum_violation_time_claimed':False}
        for k,x in scalar.items():
            equal(witness[k],x,'periodic witness scalar:'+k)
        R,_,_=periodic_details(ctx,case)
        m=p['low']-v[1]+R[0]+D/p['H']if side=='LOWER'else v[0]+R[0]+D/p['H']-p['high']
        M=max(abs(x)for x in model['center'])+R[1]+D/p['H']
        need(0<Q(witness['periodic_margin_lower_K'])<=m,'strict periodic margin')
        need(Q(witness['initial_difference_upper_K'])>=M,'initial contraction distance')
        need(Q(witness['transient_error_upper_K'])>=model['alpha'][1]**n*M,'finite transient containment')
        need(Q(witness['transient_error_upper_K'])<Q(witness['periodic_margin_lower_K']),'finite periodic-to-point witness')


def verify(report,pin,study_sha,prepared=None):
    p=record.checked(pin)
    need(not any(n in sys.modules for n in ['kernel','study']),'new primary imported')
    flags={'arbitrary_measurable_bounded_net_heat_covered':True,'disturbance_required_to_repeat':False,
        'commands_or_plant_retuned':False,'physical_error_bound_identified':False,'feedback_controller_added':False,
        'electricity_or_savings_evaluated':False,'old_outcomes_reclassified':False,'new_measurements':0,
        'native_or_consumer_admission':False,'physical_validation':False,'operating_authority':'none'}
    need(set(report)=={'version','status','freeze_sha256','parent_pins','counts','cases','budgets','radius_width_target_kw','unit_roles','limits',*flags},'whole report schema')
    for k,v in {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'parent_pins':source.PINS,
        'radius_width_target_kw':p['radius_width_target_kw'],'unit_roles':p['unit_roles'],'limits':p['limits'],**flags}.items():
        equal(report[k],v,'header:'+k)
    ctx=prepare(pin)if prepared is None else prepared
    need(ctx['pin']==pin,'prepared source identity')
    need(len(report['cases'])==324 and len(report['budgets'])==1296,'full registered cohort')
    leaves=0
    for actual,case in zip(report['cases'],ctx['parent']['cases'],strict=True):
        f=ctx['finite'][case['case_id']]
        common={k:case[k]for k in ['case_id','source_case_id','amplitude_K','initial_half_width_K','repeat_dwell_status']}
        common.update(parent_all_future_status=case['infinite_time_comfort_status'],parent_finite_case_sha256=record.digest(f))
        for k,v in common.items():
            equal(actual[k],v,'case identity:'+k)
        if case['infinite_time_comfort_status']=='REFUTED_IN_FIRST_48H':
            expected={**common,'status':'NO_NONNEGATIVE_ROBUST_RADIUS','radius_interval_kw':None,'upper_support':None,
                'zero_disturbance_admitted':False,'excluded_probe_kw':Q(0),'excluded_probe_witness':{'kind':'PARENT_ZERO_DISTURBANCE_POINT','parent_case_id':case['case_id']}}
            equal(actual,expected,'empty nonnegative radius')
            continue
        need(set(actual)==set(common)|{'status','radius_interval_kw','periodic_radius_lower_kw','first_horizon_radius_lower_kw','upper_support',
            'cover_trees','cover_leaves','point_support_queries','cover_cap_exhausted','zero_disturbance_admitted','excluded_probe_kw','excluded_probe_witness'},'admitted case schema')
        need(actual['zero_disturbance_admitted']is True,'zero disturbance membership')
        lower,upper=map(Q,actual['radius_interval_kw'])
        need(0<=lower<=upper,'ordered radius')
        width=upper-lower
        need(actual['status']==('RADIUS_ENCLOSED'if width<=Q(p['radius_width_target_kw'])else 'RADIUS_WIDTH_UNRESOLVED'),'radius resolution status')
        need(type(actual['cover_cap_exhausted'])is bool and (actual['status']=='RADIUS_ENCLOSED'or actual['cover_cap_exhausted']),'unresolved cap reporting')
        model=ctx['models'][case['source_case_id']]
        params=model['p']
        R,periodic_low,periodic_high=periodic_details(ctx,case)
        per_lower=min(params['H']*(Q(case['periodic_temperature_min_c'][0])-params['low']),params['H']*(params['high']-Q(case['periodic_temperature_max_c'][1])))
        need(Q(actual['periodic_radius_lower_kw'])==per_lower and 0<=lower<=per_lower,'periodic radius lower')
        need(len(actual['cover_trees'])==len(model['holds']),'every hold covered')
        first_lower=Q(actual['first_horizon_radius_lower_kw'])
        need(first_lower>=0 and lower==max(Q(0),min(per_lower,first_lower)),'declared lower composition')
        count=0
        for hid,(tree,h)in enumerate(zip(actual['cover_trees'],model['holds'],strict=True)):
            for a,b in cover(tree,h['left'],h['right'],p['maximum_cover_depth']):
                need(first_lower<=leaf_bound(ctx,case,hid,a,b),'whole-leaf disturbance radius')
                count+=1
        need(count==actual['cover_leaves']and count<=p['maximum_cover_leaves_per_case'],'complete leaf count')
        need(actual['point_support_queries']==2*count+len(model['holds'])-1,'unique evaluated support count')
        leaves+=count
        check_support(ctx,case,actual['upper_support'])
        need(upper==Q(actual['upper_support']['threshold_interval_kw'][1]),'selected support upper')
        need(Q(actual['excluded_probe_kw'])==upper+Q(p['radius_width_target_kw']),'strict probe budget')
        check_witness(ctx,case,actual['upper_support'],actual['excluded_probe_kw'],actual['excluded_probe_witness'])
    by_id={c['case_id']:c for c in report['cases']}
    old_by={c['case_id']:c for c in ctx['parent']['cases']}
    expected_order=[(c['case_id'],D)for c in report['cases']for D in p['heat_disturbance_budgets_kw']]
    need([(r['case_id'],r['disturbance_budget_kw'])for r in report['budgets']]==expected_order,'all budget roles in order')
    for b in report['budgets']:
        need(set(b)=={'case_id','disturbance_budget_kw','status','witness','repeat_dwell_status','joint_thermal_and_dwell_certified'},'budget schema')
        c=by_id[b['case_id']]
        old=old_by[b['case_id']]
        D=Q(b['disturbance_budget_kw'])
        if c['radius_interval_kw']is None:
            status='REFUTED_BY_ZERO_DISTURBANCE'
            equal(b['witness'],c['excluded_probe_witness'],'old zero-input witness')
        else:
            low,high=map(Q,c['radius_interval_kw'])
            status='CERTIFIED_ARBITRARY_DISTURBANCE_ALL_TIME'if D<=low else 'REFUTED_BY_CONSTANT_DISTURBANCE'if D>high else 'UNRESOLVED_RADIUS_BRACKET'
            if status=='REFUTED_BY_CONSTANT_DISTURBANCE':
                check_witness(ctx,old,c['upper_support'],D,b['witness'])
            else:
                need(b['witness']is None,'no fabricated witness')
        need(b['status']==status and b['repeat_dwell_status']==old['repeat_dwell_status'],'budget result/dwell')
        need(b['joint_thermal_and_dwell_certified']is (status=='CERTIFIED_ARBITRARY_DISTURBANCE_ALL_TIME'and old['repeat_dwell_status']=='CERTIFIED_REPEAT_DWELL'),'joint result')
    counts={'source_cases':324,'source_schedules':27,'source_weather_roles':108,
        'radius_statuses':dict(Counter(r['status']for r in report['cases'])),'new_cover_leaves':leaves,
        'upper_support_kinds':dict(Counter(r['upper_support']['kind']for r in report['cases']if r['upper_support']is not None)),
        'excluded_probe_witnesses':sum(r['zero_disturbance_admitted']for r in report['cases']),
        'budget_roles':1296,'budget_statuses':dict(Counter(r['status']for r in report['budgets'])),
        'joint_thermal_and_dwell_certificates':sum(r['joint_thermal_and_dwell_certified']for r in report['budgets'])}
    equal(report['counts'],counts,'all counts')
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,'counts':counts,
        'independent_checks':{'old_cover_leaves_rebuilt':7470,'old_violation_points_rebuilt':302,'old_periodic_endpoints_rebuilt':2651,
            'new_radius_cover_leaves_checked':leaves,'radius_cases_checked':324,'budget_roles_checked':1296},
        'adaptive_search_rerun':False,'new_primary_kernel_or_study_imported':False,'inherited_secondary_API_source_Fraction_and_written_theory_shared':True,
        'formal_proof_checker':False,'physical_validation':False}


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=['capture','replay'])
    cli.add_argument('--freeze-sha256',required=True)
    cli.add_argument('--study-sha256',required=True)
    cli.add_argument('--audit-sha256')
    a=cli.parse_args()
    need(record.sha(record.HERE/'results/study.json')==a.study_sha256,'external study identity')
    if a.mode=='capture':
        record.write(record.HERE/'results/first-audit-attempt.json',{'freeze_sha256':a.freeze_sha256,'study_sha256':a.study_sha256,'preserve_on_failure':True})
    result=verify(record.load(record.HERE/'results/study.json'),a.freeze_sha256,a.study_sha256)
    path=record.HERE/'results/audit.json'
    if a.mode=='capture':
        record.write(path,result)
    elif record.sha(path)!=a.audit_sha256 or path.read_bytes()!=record.encoded(result):
        raise ValueError('exact audit replay differs')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'counts':result['counts']},sort_keys=True))
