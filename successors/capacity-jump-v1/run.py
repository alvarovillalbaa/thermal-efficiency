"""Capture or replay the refined reserve and single-jump bounds."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import json

from source import (HERE, audit_path, directed_margin, independent, kernel, margin_bracket,
                    need, primary_path, record, sources, verify_margin)


def support_bounds(plan,card,p,*,alternate=False):
    path,math = (audit_path,independent) if alternate else (primary_path,kernel)
    (C,H,air,span,A,W,lo,hi,period),holds,starts,periodic = path(plan,p)
    support = card['support']
    if support['kind']=='PERIODIC':
        return {'kind':'PERIODIC_LIMIT','period_h':period},periodic
    need(support['kind']=='FINITE','known support kind')
    index,time = support['hold_index'],Q(support['time_h'])
    start,end,on = holds[index]
    need(start<=time<=end and time>=0,'support within the actual first-period hold')
    tau = C/H
    center = math.step(starts[index],air+span*on,time-start,tau)
    lower,upper = directed_margin(plan['side'],center,lo,hi)
    weather_lower,weather_upper = math.weather(time,time,tau,W,A)
    kind = 'FIRST_PERIOD' if time else 'INITIAL_LIMIT'
    return {'kind':kind,'time_h':time,'hold_index':index},[lower-weather_upper,upper-weather_lower]


def point_certificate(plan,card,protocol,slack):
    witness,room = support_bounds(plan,card,protocol)
    return {'job_id':plan['job_id'],'direction':plan['side'],'constant_conductance_kw_K':Q(plan['H_kw_K']),
            'support':witness,'pre_jump_reserve_K':[room[0]-slack,room[1]+slack]}


def classify(budget,interval):
    lower,upper = interval
    return 'CERTIFIED' if budget<=lower else 'REFUTED' if budget>upper else 'UNRESOLVED'


def assemble(parent,prior,p,margins,refined,points):
    by_job = {point['job_id']:point for point in points}
    budgets = list(map(Q,parent['mismatch_budgets_K']))
    chosen = p['target']['role_id']
    counts = Counter()
    transitions = Counter()
    rows = []
    for old in prior['roles']:
        role = old['role_id']
        if old['class']!='FINITE_EXCHANGE_GAIN':
            counts[old['class']] += 1
            rows.append({'role_id':role,'class':old['class'],'budget_decisions':old['budget_decisions']})
            continue
        c,M = map(Q,old['capacitance_kwh_K'])
        jump_gain = (M-c)/M
        lower,upper = map(Q,old['mismatch_interval_K'])
        ids = old['critical_job_ids']
        if role==chosen:
            one = refined['job_id']
            values = [Q((refined if i==one else margins[i])['margin_interval_K'][0]) for i in ids]
            lower = max(lower,min(values)/Q(old['sharp_gain_K_per_K']))
        jump,which = min((by_job[i]['pre_jump_reserve_K'][1]/jump_gain,i) for i in ids)
        interval = [lower,min(upper,jump)]
        need(0<interval[0]<=interval[1],'consistent sufficient and necessary bounds')
        status = [classify(b,interval) for b in budgets]
        for b,earlier,after in zip(budgets,old['budget_decisions'],status,strict=True):
            need(earlier=='UNRESOLVED' or earlier==after,'original decisive outcomes preserved')
            if earlier!=after:
                transitions[f'{b}|{after}'] += 1
            counts[f'{b}|{after}'] += 1
        counts['strictly_tighter_upper'] += jump<upper
        rows.append({'role_id':role,'class':old['class'],'mismatch_interval_K':interval,
                     'jump_gain_K_per_K':jump_gain,'jump_upper_K':jump,'jump_witness_job_id':which,
                     'jump_is_limiting':jump<=upper,'budget_decisions':status})
    eligible = [r for r in rows if r['class']=='FINITE_EXCHANGE_GAIN']
    need(len(rows)==5832 and len(eligible)==171,'same complete denominator')
    common = [min(row['mismatch_interval_K'][j] for row in eligible) for j in (0,1)]
    target = rows[chosen]
    test = Q(p['target']['test_budget_K'])
    point = by_job[target['jump_witness_job_id']]
    rise = target['jump_gain_K_per_K']*test
    violation = [rise-r for r in reversed(point['pre_jump_reserve_K'])]
    need(point['support']['kind']=='FIRST_PERIOD' and target['jump_is_limiting'] and violation[0]>0 and
         classify(test,target['mismatch_interval_K'])=='REFUTED','strict targeted violation at the registered budget')
    witness = {'role_id':chosen,'point':point,'mismatch_K':test,'temperature_step_K':rise,
               'violation_K':violation,'weather_phase':'fixed phase aligning the finite filtered sinusoid with the direction'}
    return {'roles':rows,'common_mismatch_interval_K':common,'targeted_witness':witness,
            'counts':{'box_roles':len(rows),'directed_points':len(points),'variable_capacity_roles':len(eligible),
                      'supports_by_kind':dict(Counter(x['support']['kind'] for x in points)),
                      'refined_cover_leaves':refined['cover_leaves'],'budget_and_role_counts':dict(counts),
                      'prior_unresolved_decisions_changed':dict(transitions)}}


def study(p,pin,data):
    protocol,parent,jobs,margins = data
    target = p['target']['critical_job_id']
    refinement = {**protocol,**p['refinement']}
    new = margin_bracket(jobs[target],refinement)
    need(new['width_status']=='ENCLOSED','registered directed reserve width')
    selected = {**margins,target:new}
    slack = Q(p['point_audit_slack_K'])
    points = [point_certificate(job,selected[i],protocol,slack) for i,job in sorted(jobs.items())]
    result = assemble(protocol,parent,p,margins,new,points)
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'refined_reserve':new,
            'jump_points':points,**result,'physical_validation':False,'new_measurements':0}


def audit(p,result):
    protocol,parent,jobs,margins = sources(p)
    target,new = p['target']['critical_job_id'],result['refined_reserve']
    leaves = verify_margin(new,jobs[target],{**protocol,**p['refinement']})
    need(leaves==result['counts']['refined_cover_leaves'] and
         new['margin_interval_K'][1]-new['margin_interval_K'][0]<=Q(p['refinement']['temperature_margin_width_K']),
         'independent directed cover and target width')
    points = result['jump_points']
    need([point['job_id'] for point in points]==sorted(jobs),'complete distinct jump points')
    for point in points:
        i = point['job_id']
        witness,room = support_bounds(jobs[i],new if i==target else margins[i],protocol,alternate=True)
        lo,hi = point['pre_jump_reserve_K']
        need(witness==point['support'] and 0<lo<=room[0]<=room[1]<=hi and point['direction']==jobs[i]['side'] and
             point['constant_conductance_kw_K']==Q(jobs[i]['H_kw_K']),'independently checked signed jump reserve')
    checked = assemble(protocol,parent,p,margins,new,points)
    need(all(result[k]==v for k,v in checked.items()),'all jump bounds and decisions reconcile')
    return {'status':'PASS','freeze_sha256':result['freeze_sha256'],'counts':checked['counts'],
            'independent_jump_points':len(points),'independent_refined_cover_leaves':leaves,'physical_validation':False}


def artifact(path,data,first):
    if first:
        record.write(path,data)
    else:
        need(record.encoded(data)==path.read_bytes(),f'exact replay of {path.name}')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    freeze_path = HERE/'freeze.json'
    pin = args.freeze_sha256
    need(pin==record.sha(freeze_path),'externally pinned freeze')
    freeze,p = [record.load(HERE/f'{name}.json') for name in ('freeze','protocol')]
    need(freeze['before_first_calculation'] and freeze['version']==p['version'],'same registered study')
    for name,digest in freeze['files_sha256'].items():
        need(record.sha(record.child(HERE,name))==digest,f'unchanged registered file {name}')
    first = args.mode=='capture'
    out = HERE/'results'
    if first:
        out.mkdir()
        artifact(out/'first-attempt.json',{'freeze_sha256':pin,'exclusive':True},True)
    result = study(p,pin,sources(p))
    artifact(out/'study.json',result,first)
    artifact(out/'audit.json',audit(p,result),first)
    print(json.dumps({'status':'PASS','counts':result['counts'],'scientific_sha256':
                      {name:record.sha(out/f'{name}.json') for name in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
