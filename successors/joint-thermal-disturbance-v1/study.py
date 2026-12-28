"""Assemble exact directional intersections for all old box roles."""

from collections import Counter
from fractions import Fraction as Q

from radius import bracket
from sources import need, record


def classify(interval,budgets):
    if interval is None:
        return ['REFUTED_BY_ZERO_DISTURBANCE']*len(budgets)
    lo,hi = interval
    return ['CERTIFIED' if d<=lo else 'REFUTED' if d>hi else 'UNRESOLVED' for d in budgets]


def assemble(data,jobs,links,p):
    _,_,box,card,_,_,nominal = data
    old_radii = {r['case_id']:r['radius_interval_kw'] for r in nominal['cases']}
    budgets = list(map(Q,p['disturbance_budgets_kw']))
    roles,counts_by_budget = [],Counter()
    nominal_checks = 0
    for row in links:
        interval = controlling = None
        if row['jobs'] is not None:
            selected = list(row['jobs'].values())
            interval = [min(jobs[i]['radius_interval_kw'][j] for i in selected) for j in (0,1)]
            controlling = min(selected,key=lambda i:jobs[i]['radius_interval_kw'][1])
            if row['source_variation']=='neither':
                need(all(Q(jobs[i]['C_kwh_K'])==Q(card['C_kwh_K']) and
                         Q(jobs[i]['H_kw_K'])==Q(card['H_kw_K']) for i in selected),'nominal identity')
                old = old_radii[box['cases'][row['case_index']]['case_id']]
                lo,hi = map(Q,old)
                need(max(interval[0],lo)<=min(interval[1],hi),'overlap with original nominal disturbance radius')
                nominal_checks += 1
        status = classify(interval,budgets)
        counts_by_budget.update(f"{text}|{decision}" for text,decision in zip(p['disturbance_budgets_kw'],status,strict=True))
        roles.append({**row,'radius_interval_kw':interval,'upper_support_job_id':controlling,'budgets':status})
    eligible = [r for r in roles if r['radius_interval_kw'] is not None]
    w = Q(p['radius_width_target_kw'])
    counts = {'source_cases':len(box['cases']),'box_roles':len(roles),'eligible_boxes':len(eligible),
              'old_refutations':len(roles)-len(eligible),'directional_jobs':len(jobs),
              'box_widths_within_target':sum(b-a<=w for a,b in (r['radius_interval_kw'] for r in eligible)),
              'directional_widths_within_target':sum(j['width_status']=='ENCLOSED' for j in jobs),
              'directional_cover_leaves':sum(j['cover_leaves'] for j in jobs),
              'source_holds_examined':sum(j['source_holds_examined'] for j in jobs),
              'reduced_period_jobs':sum(j['evaluation_period_h']<Q(j['horizon_h']) for j in jobs),
              'nominal_radius_overlaps':nominal_checks,'by_budget_and_status':dict(counts_by_budget),
              'limiting_upper_supports':dict(Counter(jobs[r['upper_support_job_id']]['upper_support']['kind']
                                                   for r in eligible))}
    need(all(counts[k]==v for k,v in p['counts'].items()),'fixed source denominators')
    return roles,counts


def study(p,pin,data,plans,links):
    jobs = [bracket(work,p) for work in plans]
    roles,counts = assemble(data,jobs,links,p)
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':counts,'jobs':jobs,'roles':roles,
            'physical_validation':False,'new_measurements':0,'electricity_savings_evaluated':False,
            'operating_authority':'none'}
