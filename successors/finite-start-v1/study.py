"""All inherited cycles crossed with finite initial-temperature stress bands."""
import argparse
from collections import Counter
from fractions import Fraction as Q
import time
import record
import kernel


def run(protocol,inputs,pin):
    began=time.monotonic();source=record.load(record.OWNER/inputs['source_inputs']);old=record.load(record.OWNER/inputs['source_weather_study'])
    rows=[];dwell={}
    for c in old['cases']:dwell.setdefault(c['case_id'],c)
    assert len(dwell)==27 and len(old['cases'])==108
    for c in old['cases']:
        air=Q(c['air_c']);C=Q(source['C_kwh_K']);H=Q(source['H_kw_K']);Qheat=Q(source['hp_on_heat_kw']);target=Q(inputs['initial_temperature_center_c'])
        assert target==Q(source['target_c']);B=air+Q(source['internal_gain_kw'])/H;span=Qheat/H;d=(target-B)/span
        p={'target':target,'B':B,'span':span,'tau':C/H,'low':Q(source['comfort_c'][0]),'high':Q(source['comfort_c'][1]),
            'horizon':Q(inputs['horizon_h']),'period':Q(inputs['weather_period_h'])}
        L=max(Q(c['minimum_on_h'])/d,Q(c['minimum_off_h'])/(1-d));assert L==c['minimum_period_query']['period_h']
        A=Q(c['amplitude_K']);assert str(A) in inputs['outdoor_amplitude_K']
        for rho in map(Q,inputs['initial_half_width_K']):
            result=kernel.certify(p,L,d,A,rho,protocol)
            rows.append({'case_id':c['case_id']+':A:'+str(A)+':rho:'+str(rho),'source_case_id':c['case_id'],'air_c':air,'amplitude_K':A,
                'initial_half_width_K':rho,'initial_temperature_c':[target-rho,target+rho],'minimum_on_h':c['minimum_on_h'],'minimum_off_h':c['minimum_off_h'],
                'period_h':L,'duty':d,'steady_status':c['status'],**result})
        if time.monotonic()-began>protocol['phase_wall_seconds']:raise ValueError('registered phase wall cap')
    assert len(rows)==protocol['cases'] and len({r['case_id'] for r in rows})==len(rows)
    summaries=[]
    for A in map(Q,inputs['outdoor_amplitude_K']):
        for rho in map(Q,inputs['initial_half_width_K']):
            selected=[r for r in rows if r['amplitude_K']==A and r['initial_half_width_K']==rho]
            summaries.append({'amplitude_K':A,'initial_half_width_K':rho,'cases':len(selected),'statuses':dict(Counter(r['status'] for r in selected)),
                'steady_feasible_but_start_violates':sum(r['steady_status']=='FEASIBLE' and r['status']=='VIOLATION_WITNESS' for r in selected),
                'steady_infeasible_but_finite_start_certified':sum(r['steady_status']=='INFEASIBLE' and r['status']=='CERTIFIED_ALL_PHASES' for r in selected)})
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'source_binding_sha256':record.sha(record.HERE/'source-binding.json'),
        'counts':{'cases':len(rows),'source_weather_cases':108,'dwell_pairs':27,'summaries':len(summaries),'statuses':dict(Counter(r['status'] for r in rows)),
            'continuous_cover_leaves':sum(r.get('continuous_cover_leaves',0) for r in rows),'certified_scheduled_holds':sum(r['scheduled_holds'] for r in rows if r['status']=='CERTIFIED_ALL_PHASES')},
        'cases':rows,'summaries':summaries,'new_measurements':0,'physical_validation':False,'infinite_horizon_certified':False,'initial_band_is_measured_uncertainty':False,
        'period_optimized':False,'finite_horizon_inventory_matching':False,'electricity_or_savings_evaluated':False,'new_downstream_offer_admission':False,'operating_authority':'none'}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True);p.add_argument('--study-sha256');a=p.parse_args()
    protocol=record.checked(a.freeze_sha256);path=record.HERE/'results/study.json'
    if a.mode=='capture' and path.exists():raise ValueError('preserve first capture')
    if a.mode=='replay' and record.sha(path)!=a.study_sha256:raise ValueError('external study pin')
    obj=run(protocol,record.load(record.HERE/'inputs.json'),a.freeze_sha256)
    if a.mode=='capture':record.write(path,obj)
    elif path.read_bytes()!=record.encoded(obj):raise ValueError('exact study replay')
    print({'status':'PASS','mode':a.mode,'sha256':record.sha(path),'counts':obj['counts']})
