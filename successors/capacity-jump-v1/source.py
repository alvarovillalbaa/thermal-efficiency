"""Reopen the complete parent cohort and its certified reserve records."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'capacity-exchange-v1'
OWNER = HERE.parents[1]
sys.path.insert(0,str(PARENT))
from exchange_source import independent, kernel, matrix, need, record, reopen
from margins import audit_path, directed_margin, margin_bracket, primary_path, verify_margin
sys.path.pop(0)


def sources(p):
    pins = p['source_files_sha256']
    for name,digest in pins.items():
        need(record.sha(record.child(OWNER,name))==digest,f'accepted capacity-exchange source {name}')
    protocol,freeze = [record.load(PARENT/f'{name}.json') for name in ('protocol','freeze')]
    study,audit = [record.load(PARENT/'results'/f'{name}.json') for name in ('study','audit')]
    pin = pins['successors/capacity-exchange-v1/freeze.json']
    owner_receipt = record.load(OWNER/'docs/results/2026/11-25/capacity-exchange-verification.json')
    need(owner_receipt['status']==study['status']==audit['status']=='PASS' and
         owner_receipt['counts']==study['counts']==audit['counts'] and
         owner_receipt['freeze_sha256']==study['freeze_sha256']==audit['freeze_sha256']==pin and
         freeze['version']==protocol['version'] and freeze['before_first_complete_matrix'] and
         freeze['source_files_sha256']==protocol['source_files_sha256'], 'accepted parent science')
    need(all(owner_receipt['scientific_sha256'][name]==pins[f'successors/capacity-exchange-v1/results/{name}.json']
             for name in ('study','audit')),'same owner outputs')
    for name,digest in freeze['files_sha256'].items():
        need(record.sha(record.child(PARENT,name))==digest,f'bound parent method {name}')
    jobs,_,geometry = matrix(protocol,reopen(protocol))
    need(len(geometry)==len(study['roles'])==5832 and study['counts']['varying_capacity_boxes']==171,
         'all original box roles reopen')
    for card,old in zip(geometry,study['roles'],strict=True):
        need(all(old[k]==record.pack(v) for k,v in card.items()),'same bound role geometry')
    margins = {row['job_id']:row for row in study['critical_margins']}
    need(set(jobs)==set(margins) and len(jobs)==342,'all directional reserve supports')
    target = p['target']
    role = study['roles'][target['role_id']]
    job = target['critical_job_id']
    k = protocol['mismatch_budgets_K'].index(target['test_budget_K'])
    need(role['role_id']==target['role_id'] and job in role['critical_job_ids'] and jobs[job]['side']=='UPPER'
         and role['budget_decisions'][k]=='UNRESOLVED' and margins[job]['support']['kind']=='FINITE',
         'same exposed target and first-period support')
    return protocol,study,jobs,margins
