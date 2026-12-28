"""Capture or replay the complete capacity-exchange margin study."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import json

from exchange_source import HERE, OWNER, independent, kernel, matrix, need, record, reopen
from margins import margin_bracket, periodic_upper, verify_margin, verify_periodic


def mix(C_before,C_after,zone,inlet):
    need(0<C_before<=C_after,'positive capacity addition')
    return (C_before*zone+(C_after-C_before)*inlet)/C_after


def cycle_fixture(p):
    value = []
    for raw in p['cycle_controls_decay_arguments']:
        x = Q(raw)
        a,b = kernel.decay(x)
        # c=1, M=2. Peak gain for the permitted exponential drain plus
        # reset cycle is X*C(end)/M with X=1.
        value.append({'argument':x,'periodic_peak_gain':[(1+a)/2-Q(1,10**9),(1+b)/2+Q(1,10**9)]})
    return value


def check_cycles(cards,p):
    need(len(cards)==len(p['cycle_controls_decay_arguments']),'all sharpness controls')
    prior_upper = Q(0)
    for card,text in zip(cards,p['cycle_controls_decay_arguments'],strict=True):
        x = Q(text)
        a,b = independent.decay(x)
        # Verify by independently dividing jump by one minus the decay
        # through the entire decreasing segment.
        loss = (Q(2)*a/(1+a),Q(2)*b/(1+b))
        jump = ((1-b)/2,(1-a)/2)
        pair = jump[0]/(1-loss[0]),jump[1]/(1-loss[1])
        lo,hi = card['periodic_peak_gain']
        need(card['argument']==x and prior_upper<lo<=pair[0]<=pair[1]<=hi<1,
             'monotone approach to exact gain supremum')
        prior_upper = hi
    return len(cards)


def collect(p,rows,finite,periodic):
    budgets = list(map(Q,p['mismatch_budgets_K']))
    result, method, tallies = [],Counter(),Counter()
    for card in rows:
        interval = witness = None
        category = card['class']
        method[category] += 1
        if category=='INHERITED_REFUTATION':
            decisions = ['REFUTED_BY_ZERO_DISTURBANCE']*len(budgets)
        elif category=='NO_CAPACITY_EXCHANGE':
            decisions = ['CERTIFIED']*len(budgets)
        else:
            g = card['sharp_gain_K_per_K']
            lower = min(finite[i]['margin_interval_K'][0] for i in card['critical_job_ids'])/g
            weakest = min((periodic[i]['margin_interval_K'][1]/factor,i)
                          for i,factor in card['periodic_jobs'])
            upper,witness = weakest
            need(0<lower<=upper,'valid sufficient and necessary mismatch bounds')
            interval = [lower,upper]
            decisions = ['CERTIFIED' if b<=lower else 'REFUTED' if b>upper else 'UNRESOLVED' for b in budgets]
        tallies.update(f'{key}|{value}' for key,value in zip(p['mismatch_budgets_K'],decisions,strict=True))
        result.append({**card,'mismatch_interval_K':interval,'upper_witness_job_id':witness,'budget_decisions':decisions})
    counts = {'box_roles':len(result),'old_refutations':method['INHERITED_REFUTATION'],
              'fixed_capacity_boxes':method['NO_CAPACITY_EXCHANGE'],'varying_capacity_boxes':method['FINITE_EXCHANGE_GAIN'],
              'both_parameters_vary':sum(r['class']=='FINITE_EXCHANGE_GAIN' and r['source_variation']=='both' for r in result),
              'finite_directional_jobs':len(finite),'periodic_cycle_limit_jobs':len(periodic),
              'finite_cover_leaves':sum(x['cover_leaves'] for x in finite.values()),
              'margin_widths_within_target':sum(x['width_status']=='ENCLOSED' for x in finite.values()),
              'budget_decisions':dict(tallies)}
    need(all(counts[k]==v for k,v in p['counts'].items()),'complete original denominator')
    return result,counts


def analyze(p,pin,data):
    support,limit,roles = matrix(p,data)
    finite = {i:margin_bracket(plan,p) for i,plan in support.items()}
    limit_results = {plan['job_id']:periodic_upper(plan,p) for plan in limit}
    rows,counts = collect(p,roles,finite,limit_results)
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':counts,'roles':rows,
            'critical_margins':list(finite.values()),'periodic_limit_margins':list(limit_results.values()),
            'cycle_controls':cycle_fixture(p),'new_measurements':0,'physical_validation':False,
            'operating_authority':'none'}


def audit(p,result):
    support,limit,roles = matrix(p,reopen(p))
    finite = {card['job_id']:card for card in result['critical_margins']}
    periodic = {card['job_id']:card for card in result['periodic_limit_margins']}
    need(set(finite)==set(support) and set(periodic)=={plan['job_id'] for plan in limit},'complete checked jobs')
    leaves = sum(verify_margin(finite[i],plan,p) for i,plan in support.items())
    for plan in limit:
        verify_periodic(periodic[plan['job_id']],plan,p)
    rows,counts = collect(p,roles,finite,periodic)
    need(rows==result['roles'] and counts==result['counts'] and leaves==counts['finite_cover_leaves'],
         'exact enclosure and cohort decisions')
    controls = check_cycles(result['cycle_controls'],p)
    return {'status':'PASS','freeze_sha256':result['freeze_sha256'],'counts':counts,
            'independent_cover_leaves':leaves,'independent_periodic_jobs':len(limit),
            'exact_cycle_controls':controls,'physical_validation':False}


def artifact(path,data,first):
    if first:
        record.write(path,data)
    else:
        need(record.encoded(data)==path.read_bytes(),f'exact replay of {path.name}')


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    cmd = cli.parse_args()
    freeze_path = HERE/'freeze.json'
    need(record.sha(freeze_path)==cmd.freeze_sha256,'externally pinned freeze')
    freeze,p = (record.load(HERE/f'{name}.json') for name in ('freeze','protocol'))
    need(freeze['version']==p['version'] and freeze['before_first_complete_matrix'] and
         freeze['source_files_sha256']==p['source_files_sha256'],'same registered design')
    for name,pin in freeze['files_sha256'].items():
        need(record.sha(record.child(HERE,name))==pin,f'unchanged successor source {name}')
    first = cmd.mode=='capture'
    out = HERE/'results'
    if first:
        out.mkdir()
        artifact(out/'first-attempt.json',{'freeze_sha256':cmd.freeze_sha256,'exclusive':True},True)
    observed = analyze(p,cmd.freeze_sha256,reopen(p))
    artifact(out/'study.json',observed,first)
    checked = audit(p,observed)
    artifact(out/'audit.json',checked,first)
    print(json.dumps({'status':'PASS','counts':observed['counts'],'scientific_sha256':
                      {name:record.sha(out/f'{name}.json') for name in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
