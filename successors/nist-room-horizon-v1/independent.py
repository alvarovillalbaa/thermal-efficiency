"""Audit window support and reconstruct endpoints using an affine closed form."""

from collections import Counter, defaultdict
from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256

from run import encoded, load_parent_module, need


def measured_edges(tables, room, prior, design):
    valid = {}
    hour = timedelta(hours=1)
    for a,(_,indoor) in tables['indoor'].items():
        b = a+hour
        if not all(x in rows for x,rows in ((b,tables['indoor']),(a,tables['outdoor']),(a,tables['hvac']),(b,tables['hvac']))):
            continue
        t0,t1 = indoor[room],tables['indoor'][b][1][room]
        environment, = tables['outdoor'][a][1]
        indoor_watts,outdoor_watts,back,supply = tables['hvac'][a][1]
        later = tables['hvac'][b][1][:2]
        if any(value is None for value in (t0,t1,environment,indoor_watts,outdoor_watts,back,supply,*later)):
            continue
        air_min,air_max = design['air_screen_degC']
        lower,upper = prior['indoor_screen_degC']
        outdoor_min,outdoor_max = prior['outdoor_screen_degC']
        if not (lower<=t0<=upper and lower<=t1<=upper and outdoor_min<=environment<=outdoor_max and
                air_min<=supply<=air_max and air_min<=back<=air_max and
                min(indoor_watts,outdoor_watts,*later)>=0):
            continue
        limit = prior['low_power_limit_W']
        draw = indoor_watts+outdoor_watts
        valid[a] = (t0,t1,environment,Q(draw,design['power_normalization_W_per_kW']),supply-back,
                    draw<=limit,sum(later)<=limit)
    return valid


def windows(stamps, edges, dates, horizons):
    chosen = defaultdict(list)
    counts = Counter()
    register = sha256()
    start,cut,end = dates
    hour = timedelta(hours=1)
    for horizon in horizons:
        for origin in stamps[:-1]:
            last = origin+horizon*hour
            phase = 'train' if start<=origin and last<cut else 'test' if cut<=origin and last<end else 'partition_edge'
            if phase=='partition_edge':
                verdict = phase
            else:
                times = [last-offset*hour for offset in reversed(range(1,horizon+1))]
                if all(t in edges for t in times):
                    path = [edges[t] for t in times]
                    low = {v for row in path for v in row[5:]}
                    verdict = 'all_low' if low=={True} else 'all_high' if low=={False} else 'threshold_crossing'
                    chosen[horizon,phase].append((verdict,path))
                else:
                    verdict = 'incomplete_edges'
            counts[f'{horizon}/{phase}/{verdict}'] += 1
            register.update(encoded([horizon,origin.isoformat(),phase,verdict]))
    return chosen,counts,register.hexdigest()


def input_record(edge):
    origin,_,outdoor,power,duct,*_ = edge
    return {'external_gradient_K':outdoor-origin,'power_kW':power,'supply_minus_return_K':duct}


def kernel(card, h):
    fixed = Q(card['intercept_K'])
    a = Q(card['coefficients']['external_gradient_K'])
    electric = Q(card['coefficients'].get('power_kW',0))
    duct = Q(card['coefficients'].get('supply_minus_return_K',0))
    r = 1-a
    weights = [(r**i)*a for i in reversed(range(h))]
    ratios = [r**i for i in reversed(range(h))]
    return fixed,a,electric,duct,r**h,weights,ratios


def endpoint_pair(steps, parameters):
    fixed,gradient,electric,duct,carry,weights,ratios = parameters
    origin,_,outside,load,lift,*_ = steps[0]
    base = carry*origin + sum(ratios)*fixed
    open_loop = base+sum(ratios)*(gradient*outside + electric*load + duct*lift)
    measured = base+sum(w*v[2]+r*(electric*v[3]+duct*v[4])
                        for w,r,v in zip(weights,ratios,steps,strict=True))
    return open_loop,measured


def reconstruct(path, coefficients, direct):
    origin, target = path[0][0],path[-1][1]
    inputs = input_record(path[0])
    endpoints = {'persistence':origin}
    for arm, card in direct.items():
        hold,measured = endpoint_pair(path,coefficients[arm])
        endpoints[f'recursive_hold_{arm}'] = hold
        endpoints[f'recursive_measured_{arm}'] = measured
        endpoints[f'direct_{arm}'] = sum((inputs[key]*v for key,v in card['coefficients'].items()),
                                         origin+card['intercept_K'])
    return {arm:estimate-target for arm,estimate in endpoints.items()}


def verify_summary(records, summary, arms):
    n = len(records)
    need(n==summary['windows'],'same matched windows')
    if not records:
        need(summary['errors']=={},'empty cohort')
        return
    baseline = [abs(row['persistence']) for row in records]
    for arm in arms:
        errors = [row[arm] for row in records]
        absolute = list(map(abs,errors))
        comparison = Counter((x>y)-(x<y) for x,y in zip(absolute,baseline,strict=True))
        expected = {'MAE_K':sum(absolute)/n,'bias_K':sum(errors)/n,'maximum_K':max(absolute),
                    'wins':comparison[-1],'losses':comparison[1],'ties':comparison[0]}
        need(summary['errors'][arm]==expected,'exact independently derived endpoint error')


def audit(p, design, prior, bodies, fields, old, report):
    independent = load_parent_module('independent')
    tables = {key:independent.parse(path,fields[key]) for key,path in bodies.items()}
    dates = [independent.stamp(prior[key]) for key in ('start','cut','end')]
    stamps = sorted(set().union(*tables.values()))
    optima, train, test = 0,0,0
    aliases = {'gradient':'gradient','hvac':'both'}
    for i,name in enumerate(prior['indoor_columns']):
        selected,counters,pin = windows(stamps,measured_edges(tables,i,prior,design),dates,p['horizons_hours'])
        saved = report['rooms'][name]
        need(counters==saved['window_dispositions'] and pin==saved['window_tape_sha256'],
             'independent window and refusal accounting')
        for h in p['horizons_hours']:
            record = saved['horizons'][str(h)]
            training = selected[h,'train']
            testing = selected[h,'test']
            need(record['training_windows']==len(training),'same independent training windows')
            inputs = [(None,None,input_record(path[0]),path[-1][1]-path[0][0]) for _,path in training]
            for role,fit in record['direct_fits'].items():
                independent.certify_training(fit,design['features'][aliases[role]],inputs)
                optima += 1
            coefficients = {role:kernel(old['rooms'][name]['fits'][alias],h) for role,alias in aliases.items()}
            values = [(regime,reconstruct(path,coefficients,record['direct_fits'])) for regime,path in testing]
            verify_summary([row for _,row in values],record['pooled'],p['models'])
            accounted = 0
            for label,subset in record['regimes'].items():
                subset_values = [row for regime,row in values if regime==label]
                verify_summary(subset_values,subset,p['models'])
                accounted += len(subset_values)
            need(accounted==len(testing),'every observed power path assigned')
            train += len(training)
            test += len(testing)
    n = test*len(p['models'])
    counts = report['counts']
    need((counts['training_windows'],counts['test_windows'],counts['scored_endpoints'],counts['joined_hours'])==
         (train,test,n,len(stamps)),'independent totals across rooms and horizons')
    return {'status':'PASS','freeze_sha256':report['freeze_sha256'],'counts':counts,
            'checked_direct_optima':optima,'checked_endpoints':n,'closed_form_recurrence':True}
