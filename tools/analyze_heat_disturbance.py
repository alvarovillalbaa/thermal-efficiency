"""Complete radius/budget/time-cover tables and descriptive thermal margins."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1]
STAGE=OWNER/'successors/heat-disturbance-v1'
OUT=OWNER/'docs/results/2026/11-22'
sys.path.insert(0,str(STAGE))
import record
import source
import audit as certificate

FREEZE='159bc0c42838899ce34b28d23000afa0a65328af229b898ba0ee83209ee54632'
STUDY='973680626dc4437f52218b221aca212b7d1871447e0c6262da6d006159e5a711'
AUDIT='7ee99212259bd2e76ec6908b81152209a03fcbb78db284b09a79eda2d9bb3dcd'


def out6(value,upper):
    x=Q(value)*10**6
    n=x.numerator//x.denominator
    if upper and n<x:
        n+=1
    return str(n//10**6)+'.'+str(n%10**6).zfill(6)


def csv_bytes(rows):
    stream=io.StringIO(newline='')
    writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def analyze():
    p=record.checked(FREEZE)
    assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    s,a=[record.load(STAGE/n)for n in ['results/study.json','results/audit.json']]
    assert s['status']==a['status']=='PASS'and a['study_sha256']==STUDY and a['counts']==s['counts']
    parent,finite,inputs,card,weather=source.accepted()
    parent_by={c['case_id']:c for c in parent['cases']}
    finite_by={c['case_id']:c for c in finite['cases']}
    cases,covers,summaries=[],[],[]
    for c in s['cases']:
        interval=c['radius_interval_kw']
        support=c['upper_support']
        cases.append({k:c[k]for k in ['case_id','source_case_id','amplitude_K','initial_half_width_K','parent_all_future_status','status','zero_disturbance_admitted','repeat_dwell_status']}|
            {'radius_lower_kw':interval[0]if interval else 'EMPTY','radius_upper_kw':interval[1]if interval else 'EMPTY',
             'upper_support_kind':support['kind']if support else 'NA','upper_support_time_h':support['time_h']if support else 'NA',
             'upper_support_side':support['side']if support else 'NA','new_cover_leaves':c.get('cover_leaves',0),'excluded_probe_kw':c['excluded_probe_kw']})
        if interval is None:
            continue
        old=parent_by[c['case_id']]
        params=source.parameters(finite_by[c['case_id']],card,inputs)
        per_upper=min(params['H']*(Q(old['periodic_temperature_min_c'][1])-params['low']),params['H']*(params['high']-Q(old['periodic_temperature_max_c'][0])))
        per_lower=Q(c['periodic_radius_lower_kw'])
        lo,hi=map(Q,interval)
        summaries.append({'case_id':c['case_id'],'source_case_id':c['source_case_id'],'amplitude_K':c['amplitude_K'],'initial_half_width_K':c['initial_half_width_K'],
            'radius_interval_kw':interval,'radius_interval_W_out6':[out6(1000*lo,False),out6(1000*hi,True)],
            'width_kw':str(hi-lo),'selected_upper_support_kind':support['kind'],
            'periodic_only_radius_interval_kw':[str(per_lower),str(per_upper)],
            'finite_support_strictly_below_periodic_limit':support['kind']=='FINITE_POINT'and hi<per_lower,
            'periodic_only_overstatement_interval_W':[str(1000*max(Q(0),per_lower-hi)),str(1000*max(Q(0),per_upper-lo))]})
        lib=record.arithmetic(secondary=True)
        f=finite_by[c['case_id']]
        holds=lib.holds(Q(f['period_h']),Q(f['duty']),params['horizon'])
        for i,(tree,h)in enumerate(zip(c['cover_trees'],holds,strict=True)):
            for left,right in certificate.cover(tree,h['left'],h['right'],p['maximum_cover_depth']):
                covers.append({'case_id':c['case_id'],'hold_index':i,'left_h':str(left),'right_h':str(right),
                    'certified_all_future_radius_lower_kw':interval[0]})
    budgets=[]
    for b in s['budgets']:
        w=b['witness']
        budgets.append({k:b[k]for k in ['case_id','disturbance_budget_kw','status','repeat_dwell_status','joint_thermal_and_dwell_certified']}|
            {'witness_kind':w['kind']if w else 'NA','witness_time_h':w.get('time_h','SOURCE')if w else 'NA',
             'constant_disturbance_kw':w.get('constant_disturbance_kw','0')if w else 'NA','witness_initial_offset_K':w.get('initial_offset_K','SOURCE')if w else 'NA'})
    groups=[]
    for D in p['heat_disturbance_budgets_kw']:
        chosen=[b for b in s['budgets']if b['disturbance_budget_kw']==D]
        groups.append({'disturbance_budget_kw':D,'roles':len(chosen),'statuses':dict(Counter(b['status']for b in chosen))})
    common=[min(Q(c['radius_interval_kw'][i])for c in summaries)for i in [0,1]]
    tables={'heat-disturbance-cases.csv':cases,'heat-disturbance-budgets.csv':budgets,'heat-disturbance-covers.csv':covers}
    payloads={n:csv_bytes(rows)for n,rows in tables.items()}
    result={'status':'PASS','version':record.VERSION,'freeze_sha256':FREEZE,'study_sha256':STUDY,'audit_sha256':AUDIT,
        'counts':s['counts'],'radius_summaries':summaries,'budget_groups':groups,'maximum_radius_width_kw':str(max(Q(c['width_kw'])for c in summaries)),
        'nominally_admitted_common_radius_interval_kw':list(map(str,common)),
        'nominally_admitted_common_radius_interval_W_out6':[out6(1000*common[0],False),out6(1000*common[1],True)],
        'finite_supports_strictly_below_periodic_limit':sum(c['finite_support_strictly_below_periodic_limit']for c in summaries),
        'CSV':{n:{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'rows':len(tables[n]),'cells':sum(len(r)for r in tables[n])}for n,raw in payloads.items()},
        'new_measurements':0,'physical_error_bound_identified':False,'physical_validation':False,'native_or_consumer_admission':False,
        'same_source_roles_not_independent_trials':True,'limits':p['limits']}
    return result,payloads


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    result,payloads=analyze()
    payloads['heat-disturbance-analysis.json']=record.encoded(result)
    for n,raw in payloads.items():
        if args.check:
            assert (OUT/n).read_bytes()==raw,n
        else:
            with (OUT/n).open('xb')as stream:
                stream.write(raw)
    print(record.encoded({k:result[k]for k in ['status','counts','budget_groups','maximum_radius_width_kw','nominally_admitted_common_radius_interval_W_out6','finite_supports_strictly_below_periodic_limit','CSV']}).decode(),end='')
