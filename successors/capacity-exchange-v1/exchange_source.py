"""Match unchanged physical roles and the accepted directed heat radii."""

from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
JOINT = HERE.parent/'joint-thermal-disturbance-v1'
BOUNDARY = HERE.parent/'joint-thermal-boundary-v1'
sys.path.insert(0,str(JOINT))
from sources import independent, kernel, need, plans, record, sources
from radius import evaluation_period
sys.path.remove(str(JOINT))


def reopen(protocol):
    for name,digest in protocol['source_files_sha256'].items():
        need(record.sha(record.child(OWNER,name))==digest,f'accepted source {name}')
    joint = record.load(JOINT/'protocol.json')
    joint_freeze = record.load(JOINT/'freeze.json')
    pin = protocol['source_files_sha256']['successors/joint-thermal-disturbance-v1/freeze.json']
    original, audit = (record.load(JOINT/'results'/f'{k}.json') for k in ('study','audit'))
    need(original['status']==audit['status']=='PASS' and original['freeze_sha256']==audit['freeze_sha256']==pin
         and original['counts']==audit['counts'] and joint['version']==joint_freeze['version']
         and joint['source_files_sha256']==joint_freeze['source_files_sha256'],'same joint heat protocol and audit')
    refinement = record.load(BOUNDARY/'results/refinement.json')
    refined = record.load(BOUNDARY/'protocol.json')
    local = record.load(BOUNDARY/'freeze.json')
    need(joint_freeze['before_first_complete_matrix'] and local['before_targeted_refinement'],
         'both freezes predate their respective calculations')
    for directory,freeze in ((JOINT,joint_freeze),(BOUNDARY,local)):
        for name,digest in freeze['files_sha256'].items():
            need(record.sha(record.child(directory,name))==digest,f'bound prior method {name}')
    need(refinement['status']=='PASS' and refinement['new_test_status']=='CERTIFIED'
         and refinement['freeze_sha256']==protocol['source_files_sha256']['successors/joint-thermal-boundary-v1/freeze.json']
         and refined['parent_freeze_sha256']==pin and refined['disturbance_budget_kw']==protocol['net_heat_error_kw']
         and refined['parent_study_sha256']==protocol['source_files_sha256']['successors/joint-thermal-disturbance-v1/results/study.json']
         and refined['parent_audit_sha256']==protocol['source_files_sha256']['successors/joint-thermal-disturbance-v1/results/audit.json'],
         'prior weakest-box refinement belongs to the same 1 W study')
    joint_data = sources(joint)
    jobs,links = plans(joint_data)
    eligible = len(jobs)
    need(len(original['jobs'])==eligible==original['counts']['directional_jobs'],'same directional roles')
    bounds = {}
    for plan,old in zip(jobs,original['jobs'],strict=True):
        need(all(record.pack(v)==old[k] for k,v in plan.items()),'same unchanged heat-radius plan')
        bounds[plan['job_id']] = Q(old['radius_interval_kw'][0])
    correction = refinement['steps'][-1]
    for job in correction['jobs']:
        role = job['job_id']
        need(all(record.pack(v)==job[k] for k,v in jobs[role].items()),'same targeted directional plan')
        bounds[role] = max(bounds[role],Q(job['radius_interval_kw'][0]))
    box = joint_data[2]
    for r,expected,source in zip(original['roles'],links,box['roles'],strict=True):
        need(all(r[k]==v for k,v in expected.items()) and r['role_id']==source['role_id'],'same source roles')
        if r['jobs'] is not None:
            need(all(bounds[i]>Q(protocol['net_heat_error_kw']) for i in r['jobs'].values()),
                 'positive prior heat headroom after the weakest-box refinement')
    return jobs,links,box['roles'],bounds


def matrix(protocol,data):
    jobs,links,box,ceilings = data
    finite,periodic = {},{}
    outputs = []
    for prior,b in zip(links,box,strict=True):
        Cmin,Cmax = map(Q,b['capacitance_interval_kwh_K'])
        Hmin,Hmax = map(Q,b['conductance_interval_kw_K'])
        result = {'role_id':prior['role_id'],'case_index':prior['case_index'],
                  'source_variation':prior['source_variation'],'prior_status':prior['prior_status'],
                  'capacitance_kwh_K':[Cmin,Cmax],'conductance_kw_K':[Hmin,Hmax]}
        if prior['jobs'] is None:
            outputs.append({**result,'class':'INHERITED_REFUTATION'})
        elif Cmin==Cmax:
            outputs.append({**result,'class':'NO_CAPACITY_EXCHANGE'})
        else:
            ratio = (Cmax-Cmin)/Cmin
            tracked = {}
            for side,index in prior['jobs'].items():
                earlier = jobs[index]
                finite[index] = {**earlier,'parent_radius_lower_kw':ceilings[index]}
                for H in sorted({Hmin,Hmax}):
                    key = prior['case_index'],Cmax,H,side
                    if key not in periodic:
                        periodic[key] = {**earlier,'job_id':len(periodic),'C_kwh_K':Cmax,'H_kw_K':H}
                    work = periodic[key]
                    tracked[work['job_id']] = ratio*Hmin/H
            outputs.append({**result,'class':'FINITE_EXCHANGE_GAIN','sharp_gain_K_per_K':ratio,
                            'critical_job_ids':list(prior['jobs'].values()),'periodic_jobs':list(tracked.items())})
    return finite,list(periodic.values()),outputs
