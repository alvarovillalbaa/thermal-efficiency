"""Every source role and complete all-future disturbance-radius certificate."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import json
import time
import kernel
import record
import source


def run(pin,protocol):
    began=time.monotonic()
    parent,finite,inputs,card,weather=source.accepted()
    old={c['case_id']:c for c in finite['cases']}
    rows,budgets=[],[]
    for c in parent['cases']:
        f=old[c['case_id']]
        p=source.parameters(f,card,inputs)
        common={k:c[k]for k in ['case_id','source_case_id','amplitude_K','initial_half_width_K','repeat_dwell_status']}
        common.update(parent_all_future_status=c['infinite_time_comfort_status'],parent_finite_case_sha256=record.digest(f))
        if c['infinite_time_comfort_status']=='REFUTED_IN_FIRST_48H':
            result={'status':'NO_NONNEGATIVE_ROBUST_RADIUS','radius_interval_kw':None,'upper_support':None,
                'zero_disturbance_admitted':False,'excluded_probe_kw':Q(0),'excluded_probe_witness':{'kind':'PARENT_ZERO_DISTURBANCE_POINT','parent_case_id':c['case_id']}}
        else:
            if c['infinite_time_comfort_status']!='CERTIFIED_ALL_FUTURE_TIMES':
                raise ValueError('registered parent status')
            schedule=parent['schedules'][c['source_case_id']]
            result=kernel.radius(p,Q(f['period_h']),Q(f['duty']),Q(c['amplitude_K']),Q(c['initial_half_width_K']),c,schedule,protocol)
            probe=result['radius_interval_kw'][1]+Q(protocol['radius_width_target_kw'])
            witness=kernel.violation(probe,result['upper_support'],p,Q(c['amplitude_K']),Q(c['initial_half_width_K']),
                Q(f['period_h']),Q(f['duty']),c,schedule,protocol['maximum_constructive_cycles'])
            result.update(zero_disturbance_admitted=True,excluded_probe_kw=probe,excluded_probe_witness=witness)
        rows.append({**common,**result})
        for text in protocol['heat_disturbance_budgets_kw']:
            D=Q(text)
            witness=None
            if result['radius_interval_kw']is None:
                status='REFUTED_BY_ZERO_DISTURBANCE'
                witness=result['excluded_probe_witness']
            elif D<=result['radius_interval_kw'][0]:
                status='CERTIFIED_ARBITRARY_DISTURBANCE_ALL_TIME'
            elif D>result['radius_interval_kw'][1]:
                status='REFUTED_BY_CONSTANT_DISTURBANCE'
                witness=kernel.violation(D,result['upper_support'],p,Q(c['amplitude_K']),Q(c['initial_half_width_K']),
                    Q(f['period_h']),Q(f['duty']),c,parent['schedules'][c['source_case_id']],protocol['maximum_constructive_cycles'])
            else:
                status='UNRESOLVED_RADIUS_BRACKET'
            budgets.append({'case_id':c['case_id'],'disturbance_budget_kw':text,'status':status,'witness':witness,
                'repeat_dwell_status':c['repeat_dwell_status'],'joint_thermal_and_dwell_certified':status=='CERTIFIED_ARBITRARY_DISTURBANCE_ALL_TIME'and c['repeat_dwell_status']=='CERTIFIED_REPEAT_DWELL'})
        if time.monotonic()-began>protocol['phase_wall_seconds']:
            raise ValueError('registered phase wall cap')
    counts={'source_cases':len(rows),'source_schedules':27,'source_weather_roles':len(weather),
        'radius_statuses':dict(Counter(r['status']for r in rows)),
        'new_cover_leaves':sum(r.get('cover_leaves',0)for r in rows),
        'upper_support_kinds':dict(Counter(r['upper_support']['kind']for r in rows if r['upper_support']is not None)),
        'excluded_probe_witnesses':sum(r['zero_disturbance_admitted']for r in rows),
        'budget_roles':len(budgets),'budget_statuses':dict(Counter(r['status']for r in budgets)),
        'joint_thermal_and_dwell_certificates':sum(r['joint_thermal_and_dwell_certified']for r in budgets)}
    if (len(rows),len(budgets))!=(324,1296):
        raise ValueError('complete new cohort')
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'parent_pins':source.PINS,'counts':counts,
        'cases':rows,'budgets':budgets,'radius_width_target_kw':protocol['radius_width_target_kw'],
        'unit_roles':protocol['unit_roles'],'limits':protocol['limits'],
        'arbitrary_measurable_bounded_net_heat_covered':True,'disturbance_required_to_repeat':False,
        'commands_or_plant_retuned':False,'physical_error_bound_identified':False,'feedback_controller_added':False,
        'electricity_or_savings_evaluated':False,'old_outcomes_reclassified':False,'new_measurements':0,
        'native_or_consumer_admission':False,'physical_validation':False,'operating_authority':'none'}


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=['capture','replay'])
    cli.add_argument('--freeze-sha256',required=True)
    cli.add_argument('--study-sha256')
    a=cli.parse_args()
    p=record.checked(a.freeze_sha256)
    if a.mode=='capture':
        record.write(record.HERE/'results/first-study-attempt.json',{'freeze_sha256':a.freeze_sha256,'preserve_on_failure':True})
    result=run(a.freeze_sha256,p)
    path=record.HERE/'results/study.json'
    if a.mode=='capture':
        record.write(path,result)
    elif record.sha(path)!=a.study_sha256 or path.read_bytes()!=record.encoded(result):
        raise ValueError('exact study replay differs')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'counts':result['counts']},sort_keys=True))
