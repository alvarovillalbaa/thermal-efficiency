"""Certify source admission, least-squares optimality and matched forecast errors."""

from collections import Counter, defaultdict
import csv
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256

from run import encoded, need


def stamp(x):
    return datetime.strptime(x.replace('T',' '),'%Y-%m-%d %H:%M:%S%z').astimezone(timezone.utc)


def parse(path, columns):
    with path.open(newline='',encoding='utf-8-sig') as src:
        rows = csv.reader(src)
        head = next(rows)
        n = head.index('Timestamp')
        indices = [head.index(k) for k in columns]
        result = {}
        previous = None
        for row in rows:
            label = row[n]
            at = stamp(label)
            need(previous is None or at > previous,'strict independent hour order')
            vals = []
            for i in indices:
                text = row[i].strip()
                val = Decimal(text) if text.lower() not in ('','na') else None
                vals.append(Q(val) if val is not None and val.is_finite() else None)
            result[at] = label,vals
            previous = at
    return result


def reproduce(protocol, prior, tables):
    start,cut,end = (stamp(prior[k]) for k in ('start','cut','end'))
    stamps = sorted(set().union(*tables.values()))
    filters = sha256()
    counts = {}
    sets = {}
    rooms = prior['indoor_columns']
    for name in rooms:
        counts[name] = Counter()
        sets[name] = defaultdict(list)
    for a,b in zip(stamps,stamps[1:]):
        segment = 'train' if start<=a and b<cut else 'test' if cut<=a and b<end else 'partition_edge'
        for j,name in enumerate(rooms):
            entry = None
            if segment == 'partition_edge':
                reason = segment
            elif a+timedelta(hours=1)!=b:
                reason = 'non_hourly'
            elif not all(a in reader and b in reader for reader in tables.values()):
                reason = 'unmatched_source'
            else:
                month,temps = tables['indoor'][a]
                t0,t1 = temps[j],tables['indoor'][b][1][j]
                out = tables['outdoor'][a][1][0]
                leading = tables['hvac'][a][1]
                lagging = tables['hvac'][b][1][:2]
                if any(x is None for x in (t0,t1,out,*leading,*lagging)):
                    reason = 'missing'
                elif min(t0,t1)<prior['indoor_screen_degC'][0] or max(t0,t1)>prior['indoor_screen_degC'][1] or not (
                        prior['outdoor_screen_degC'][0]<=out<=prior['outdoor_screen_degC'][1]):
                    reason = 'room_or_weather_screen'
                elif min(leading[2:])<protocol['air_screen_degC'][0] or max(leading[2:])>protocol['air_screen_degC'][1]:
                    reason = 'duct_screen'
                elif min(leading[:2]+lagging)<0:
                    reason = 'negative_power'
                else:
                    start_high,end_high = (sum(w)>prior['low_power_limit_W'] for w in (leading[:2],lagging))
                    regimes = (('low_to_low','low_to_high'),('high_to_low','high_to_high'))
                    reason = regimes[start_high][end_high]
                    entry = ({'external_gradient_K':out-t0,
                              'power_kW':Q(sum(leading[:2]),protocol['power_normalization_W_per_kW']),
                              'supply_minus_return_K':leading[3]-leading[2]}, t1-t0)
                    sets[name][segment].append((month[:7],reason,*entry))
            counts[name][segment+'/'+reason] += 1
            filters.update(encoded([name,a.isoformat(),b.isoformat(),segment,reason,entry]))
    return sets, counts, filters.hexdigest()


def certify_training(card, features, series):
    need(set(card['coefficients'])==set(features),'same fitted variable set')
    if not features:
        need(card['intercept_K']==0,'persistence forecast')
        return
    gradients = Counter()
    for _,_,variables,actual in series:
        error = card['intercept_K'] - actual
        error += sum(variables[key]*slope for key,slope in card['coefficients'].items())
        gradients['constant'] += error
        for key in card['coefficients']:
            gradients[key] += error*variables[key]
    need(gradients['constant']==0 and all(gradients[k]==0 for k in features if k!='external_gradient_K'),
         'exact free parameter optimality')
    a = card['coefficients']['external_gradient_K']
    slope = gradients['external_gradient_K']
    need((a==0 and slope>=0) or (a==1 and slope<=0) or (0<a<1 and slope==0),
         'exact bounded coefficient optimality')


def verify_scores(rows, fits, report):
    need(report['pairs']==len(rows),'same complete audit cohort')
    if not rows:
        need(report['metrics']=={}, 'no supported rows')
        return
    expected = defaultdict(list)
    for _,_,x,y in rows:
        for arm,card in fits.items():
            variables = [x[k]*card['coefficients'][k] for k in card['coefficients']]
            expected[arm].append(sum(variables,card['intercept_K'])-y)
    reference = list(map(abs,expected['gradient']))
    for arm,errors in expected.items():
        absolute = list(map(abs,errors))
        pairs = list(zip(absolute,reference,strict=True))
        target = {'MAE_K':sum(absolute)/len(rows),'bias_K':sum(errors)/len(rows),'maximum_K':max(absolute),
                  'wins':sum(a<b for a,b in pairs),'losses':sum(a>b for a,b in pairs),
                  'ties':sum(a==b for a,b in pairs)}
        need(report['metrics'][arm]==target,'exact independently reconstructed forecast summary')


def verify(protocol, prior, bodies, fields, result):
    tables = {name:parse(raw,fields[name]) for name,raw in bodies.items()}
    sets, statuses, tape = reproduce(protocol,prior,tables)
    outcomes = result['counts']
    need(tape==result['admission_tape_sha256'] and statuses==outcomes['pair_outcomes'] and
         {k:len(t) for k,t in tables.items()}==outcomes['source_rows'] and
         len(set().union(*tables.values()))==outcomes['union_hours'] and
         len(set.intersection(*(set(t) for t in tables.values())))==outcomes['joined_hours'],
         'independent full source and pair identities')
    total_training, total_testing, optima = 0,0,0
    for name, report in result['rooms'].items():
        train,test = sets[name]['train'],sets[name]['test']
        need(len(train)==report['training_pairs'],'same whole training period')
        total_training += len(train)
        total_testing += len(test)
        for arm,features in protocol['features'].items():
            certify_training(report['fits'][arm],features,train)
            optima += bool(features)
        verify_scores(test,report['fits'],report['pooled'])
        for field,index in (('months',0),('regimes',1)):
            n = 0
            for key, collection in report[field].items():
                subset = [x for x in test if x[index]==key]
                verify_scores(subset,report['fits'],collection)
                n += len(subset)
            need(n==len(test),'complete scored strata')
    points = total_testing*len(protocol['features'])
    need((total_training,total_testing,points)==
         (outcomes['train_pairs'],outcomes['test_pairs'],outcomes['scored_residuals']),'full scoring counts')
    return {'status':'PASS','freeze_sha256':result['freeze_sha256'],'counts':outcomes,
            'checked_training_optima':optima,'checked_forecasts':points}
