"""Reopen the sole undecided joint heat budget at finer precision."""

import argparse
import json
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'joint-thermal-disturbance-v1'
sys.path.insert(0,str(PARENT))
from check_radius import check_job
from radius import bracket
from sources import need, plans, record, sources
from study import classify


def compute(p,freeze_sha):
    files = {'freeze':PARENT/'freeze.json', 'study':PARENT/'results/study.json',
             'audit':PARENT/'results/audit.json'}
    for key,path in files.items():
        need(record.sha(path)==p[f'parent_{key}_sha256'],'frozen parent '+key)
    freeze = record.load(files['freeze'])
    for name,digest in freeze['files_sha256'].items():
        need(record.sha(record.child(PARENT,name))==digest,'unaltered scientific method')
    parent = record.load(files['study'])
    audit = record.load(files['audit'])
    need(parent['status']==audit['status']=='PASS' and parent['counts']==audit['counts'] and
         audit['freeze_sha256']==parent['freeze_sha256']==p['parent_freeze_sha256'],'accepted parent matrix')
    previous = record.load(PARENT/'protocol.json')
    index = previous['disturbance_budgets_kw'].index(p['disturbance_budget_kw'])
    pending = [(r['role_id'],i) for r in parent['roles'] for i,v in enumerate(r['budgets']) if v=='UNRESOLVED']
    need(pending==[(p['role_id'],index)],'single prior ambiguity at the registered threshold')
    jobs,roles = plans(sources(previous))
    entity = roles[p['role_id']]
    old_job_ids = parent['roles'][p['role_id']]['jobs']
    need(entity['jobs']==old_job_ids,'same directional job ids')
    steps = []
    for width in p['resolution_steps_kw']:
        options = {**previous,'radius_width_target_kw':width}
        selected = [jobs[i] for i in old_job_ids.values()]
        results = [bracket(job,options) for job in selected]
        leaves = sum(check_job(r,j,options) for r,j in zip(results,selected,strict=True))
        interval = [min(j['radius_interval_kw'][k] for j in results) for k in (0,1)]
        before = list(map(Q,parent['roles'][p['role_id']]['radius_interval_kw']))
        need(max(before[0],interval[0])<=min(before[1],interval[1]),'original and refined proofs agree')
        refined = [max(before[0],interval[0]),min(before[1],interval[1])]
        status, = classify(refined,[Q(p['disturbance_budget_kw'])])
        steps.append({'radius_width_target_kw':width,'jobs':results,'independent_leaves':leaves,
                      'combined_interval_kw':refined,'status':status})
        if status!='UNRESOLVED':
            break
    other_bounds = [tuple(map(Q,r['radius_interval_kw'])) for r in parent['roles']
                    if r['radius_interval_kw'] is not None and r['role_id']!=p['role_id']]
    bounds = [*other_bounds,refined]
    return {'status':'PASS','version':p['version'],'freeze_sha256':freeze_sha,'refined_role_id':p['role_id'],
            'prior_interval_kw':before,'steps':steps,'test_budget_kw':p['disturbance_budget_kw'],
            'new_test_status':status,'final_common_interval_kw':[min(a for a,b in bounds),min(b for a,b in bounds)],
            'physical_validation':False}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    freeze = HERE/'freeze.json'
    need(record.sha(freeze)==args.freeze_sha256,'external refinement freeze')
    f = record.load(freeze)
    need(f['before_targeted_refinement'],'frozen precision control')
    for n,digest in f['files_sha256'].items():
        need(record.sha(record.child(HERE,n))==digest,'refinement source '+n)
    if args.mode=='capture':
        record.write(HERE/'results/first-attempt.json',{'freeze_sha256':args.freeze_sha256,'exclusive':True})
    answer = compute(record.load(HERE/'protocol.json'),args.freeze_sha256)
    path = HERE/'results/refinement.json'
    if args.mode=='capture':
        record.write(path,answer)
    else:
        need(record.encoded(answer)==path.read_bytes(),'exact targeted replay')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'budget_status':answer['new_test_status']}))


if __name__=='__main__':
    main()
