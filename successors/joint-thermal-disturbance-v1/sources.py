"""Match admitted boxes to their unchanged directional critical plants."""

from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
CORNER = HERE.parent/'corner-comfort-v1'
VARYING = HERE.parent/'varying-parameters-v1'
sys.path.insert(0,str(CORNER))
import kernel
import independent
import record
sys.path.pop(0)
parent = record.module('_joint_varying_parameters',VARYING/'record.py')


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sources(p):
    pins = p['source_files_sha256']
    for name,digest in pins.items():
        need(record.sha(record.child(OWNER,name))==digest,'bound source '+name)
    pin = pins['successors/varying-parameters-v1/freeze.json']
    parent.checked(pin)
    study,audit = [record.load(VARYING/'results'/f'{n}.json') for n in ('study','audit')]
    need(study['status']==audit['status']=='PASS' and study['counts']==audit['counts']
         and study['freeze_sha256']==audit['freeze_sha256']==pin,'verified time-varying cohort')
    corner,box,card = parent.parents()
    _,repeat,_,_,inputs = record.parents()
    heat_dir = HERE.parent/'heat-disturbance-v1/results'
    heat,heat_audit = [record.load(heat_dir/f'{n}.json') for n in ('study','audit')]
    need(heat['status']==heat_audit['status']=='PASS' and heat['counts']==heat_audit['counts'] and
         heat_audit['study_sha256']==pins['successors/heat-disturbance-v1/results/study.json'],'verified nominal heat radii')
    counts = p['counts']
    need(len(box['cases'])==counts['source_cases'] and
         len(study['roles'])==len(box['roles'])==counts['box_roles'],'complete role matrix')
    return study,corner,box,card,inputs,repeat['schedules'],heat


def plans(data):
    time_varying,corner,box,card,inputs,tapes,_ = data
    jobs,roles = {},[]
    for v,c,r in zip(time_varying['roles'],corner['roles'],box['roles'],strict=True):
        case_index = r['case_index']
        need(v['role_id']==c['role_id']==r['role_id'] and v['case_index']==c['case_index']==case_index and
             v['corner_role_sha256']==record.digest(c) and c['source_role_sha256']==record.digest(r),
             'identical source role')
        common = {'role_id':r['role_id'],'case_index':case_index,'source_variation':v['variation'],
                  'source_role_sha256':record.digest(v),'prior_status':v['status']}
        if v['status']==parent.REFUTED:
            roles.append({**common,'jobs':None})
            continue
        need(v['status']==parent.CERTIFIED,'accepted variation role')
        case = box['cases'][case_index]
        tape = tapes[case['source_case_id']]
        C = Q(r['capacitance_interval_kwh_K'][0])
        lo,hi = map(Q,r['conductance_interval_kw_K'])
        selected = {}
        for side,H in (('LOWER',hi),('UPPER',lo)):
            identity = case_index,C,H,side
            if identity not in jobs:
                jobs[identity] = {'job_id':len(jobs),'case_index':case_index,'case_id':case['case_id'],
                    'C_kwh_K':C,'H_kw_K':H,'air_c':case['air_c'],'amplitude_K':case['amplitude_K'],
                    'initial_half_width_K':case['initial_half_width_K'],'heat_period_h':tape['period_h'],'duty':tape['duty'],
                    'target_c':card['target_c'],'comfort_c':card['comfort_c'],'internal_gain_kw':card['internal_gain_kw'],
                    'hp_on_heat_kw':card['hp_on_heat_kw'],'horizon_h':inputs['horizon_h'],
                    'weather_period_h':inputs['weather_period_h'],'side':side,'source_tape_sha256':record.digest(tape)}
            selected[side] = jobs[identity]['job_id']
        roles.append({**common,'jobs':selected})
    return list(jobs.values()),roles
