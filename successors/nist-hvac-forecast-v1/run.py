"""Forecast room temperature from measured origin-only HVAC covariates."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path

from regression import fit, prediction

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ORIGINAL = HERE.parent / 'nist-room-drift-v1'
ACCEPTED = HERE.parent / 'nist-room-drift-v1.0.1'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(',',':'))+'\n').encode()


def bound(protocol):
    for name, sha in protocol['source_files_sha256'].items():
        need(digest(OWNER / name) == sha, f'unchanged accepted source {name}')
    prior = load(ACCEPTED / 'protocol.json')
    accepted, audit = (load(ACCEPTED / 'results' / f'{key}.json') for key in ('study','audit'))
    need(accepted['status'] == audit['status'] == 'PASS' and accepted['counts'] == audit['counts'] and
         accepted['freeze_sha256'] == audit['freeze_sha256'] == digest(ACCEPTED / 'freeze.json'), 'accepted source experiment')
    need(digest(ORIGINAL / 'freeze.json') == prior['corrected_parent_freeze_sha256'], 'unchanged original freeze')
    spec = importlib.util.spec_from_file_location('nist_source_reader', ORIGINAL / 'run.py')
    reader = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(reader)
    bodies, fields = reader.sources(prior, load(ORIGINAL / 'acquisition.json'))
    with (OWNER / prior['bound_existing']['metadata']['path']).open(newline='') as f:
        air = {row['']:row for row in csv.DictReader(f) if row[''] in protocol['air_columns']}
    need(air.keys() == set(protocol['air_columns']) and
         all(r['Units']=='degrees C' and r['Aggregation_Method']=='Average' for r in air.values()),
         'publisher duct temperature units and aggregation')
    fields['hvac'] = [*fields['hvac'],*protocol['air_columns']]
    return prior, accepted, bodies, fields, reader


def classify(a, b, room, p, prior):
    first, last = a['indoor'][2][room], b['indoor'][2][room]
    outside, = a['outdoor'][2]
    p1,p2,ret,sup = a['hvac'][2]
    p3,p4,*_ = b['hvac'][2]
    if None in (first,last,outside,p1,p2,p3,p4,ret,sup):
        return 'missing', None
    inside = prior['indoor_screen_degC']
    exterior = prior['outdoor_screen_degC']
    duct = p['air_screen_degC']
    if not all(inside[0]<=t<=inside[1] for t in (first,last)) or not exterior[0]<=outside<=exterior[1]:
        return 'room_or_weather_screen', None
    if not all(duct[0]<=t<=duct[1] for t in (ret,sup)):
        return 'duct_screen', None
    if min(p1,p2,p3,p4)<0:
        return 'negative_power', None
    threshold = prior['low_power_limit_W']
    regime = '_to_'.join('low' if w<=threshold else 'high' for w in (p1+p2,p3+p4))
    values = {'external_gradient_K':outside-first, 'power_kW':(p1+p2)/p['power_normalization_W_per_kW'],
              'supply_minus_return_K':sup-ret}
    return regime, (values,last-first)


def cohort(p, prior, tables, reader):
    names = prior['indoor_columns']
    stamps = sorted(set().union(*(t.keys() for t in tables.values())))
    start,split,end = (reader.instant(prior[key]) for key in ('start','cut','end'))
    rows = {name:defaultdict(list) for name in names}
    statuses = {name:Counter() for name in names}
    tape = sha256()
    for x,y in zip(stamps,stamps[1:]):
        a,b = ({k:t.get(s) for k,t in tables.items()} for s in (x,y))
        phase = 'train' if start<=x<y<split else 'test' if split<=x<y<end else 'partition_edge'
        for j,name in enumerate(names):
            row = None
            if phase=='partition_edge':
                verdict = phase
            elif y-x!=timedelta(hours=1):
                verdict = 'non_hourly'
            elif None in (*a.values(),*b.values()):
                verdict = 'unmatched_source'
            else:
                verdict,row = classify(a,b,j,p,prior)
            if row is not None:
                rows[name][phase].append((a['indoor'][1][:7],verdict,*row))
            statuses[name][f'{phase}/{verdict}'] += 1
            tape.update(encoded([name,x.isoformat(),y.isoformat(),phase,verdict,row]))
    counts = {'source_rows': {k:len(v) for k,v in tables.items()}, 'union_hours': len(stamps),
              'joined_hours': sum(all(x in t for t in tables.values()) for x in stamps),
              'pair_outcomes':{k:dict(v) for k,v in statuses.items()}}
    return rows, counts, tape.hexdigest()


def scores(rows, cards):
    if not rows:
        return {'pairs':0,'metrics':{}}
    differences = {name:[prediction(card,x)-y for _,_,x,y in rows] for name,card in cards.items()}
    baseline = differences['gradient']
    n = len(rows)
    out = {}
    for name, values in differences.items():
        paired = [abs(a)-abs(b) for a,b in zip(values,baseline,strict=True)]
        out[name] = {'MAE_K':sum(map(abs,values))/n,'bias_K':sum(values)/n,'maximum_K':max(map(abs,values)),
                     'wins':sum(z<0 for z in paired),'losses':sum(z>0 for z in paired),'ties':sum(z==0 for z in paired)}
    return {'pairs':n,'metrics':out}


def analyze(p, pin, accepted, row_groups, counts, tape):
    for label in ('source_rows','union_hours','joined_hours'):
        need(counts[label]==accepted['counts'][label], 'same joined source universe')
    rooms = {}
    for name, phases in row_groups.items():
        train,test = phases['train'],phases['test']
        need(train and test, 'both chronological periods populated')
        samples = [(x,y) for _,_,x,y in train]
        fits = {tag:fit(samples,features) for tag,features in p['features'].items()}
        months = {r[0] for r in test}
        regimes = ('low_to_low','low_to_high','high_to_low','high_to_high')
        rooms[name] = {'training_pairs':len(train),'fits':fits,'pooled':scores(test,fits),
                       'regimes':{r:scores([x for x in test if x[1]==r],fits) for r in regimes},
                       'months':{m:scores([x for x in test if x[0]==m],fits) for m in sorted(months)}}
    counts['train_pairs'] = sum(r['training_pairs'] for r in rooms.values())
    counts['test_pairs'] = sum(r['pooled']['pairs'] for r in rooms.values())
    counts['scored_residuals'] = counts['test_pairs']*len(p['features'])
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':counts,
            'admission_tape_sha256':tape,'rooms':rooms}


def main():
    from independent import verify

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay','preflight'))
    cli.add_argument('--freeze-sha256')
    args = cli.parse_args()
    p = load(HERE/'protocol.json')
    prior, accepted, bodies, fields, reader = bound(p)
    if args.mode=='preflight':
        print(json.dumps({'status':'PASS','hourly_bodies':sorted(bodies),'duct_fields':p['air_columns']}))
        return
    frozen = HERE/'freeze.json'
    pin = args.freeze_sha256
    need(digest(frozen)==pin,'externally pinned version')
    manifest = load(frozen)
    need(manifest['version']==p['version'] and manifest['before_first_calculation'],'registered design')
    for name, sha in manifest['files_sha256'].items():
        need(digest(HERE/name)==sha,f'unchanged frozen file {name}')
    capture,out = args.mode=='capture',HERE/'results'

    def retain(name, value):
        path, blob = out/f'{name}.json',encoded(value)
        if capture:
            with path.open('xb') as stream:
                stream.write(blob)
        else:
            need(path.read_bytes()==blob,f'exact replay {name}')

    if capture:
        out.mkdir()
        retain('first-attempt',{'freeze_sha256':pin,'exclusive':True})
    tables = {name:reader.table(body,fields[name]) for name,body in bodies.items()}
    result = analyze(p,pin,accepted,*cohort(p,prior,tables,reader))
    retain('study',result)
    retain('audit',verify(p,prior,bodies,fields,result))
    print(json.dumps({'status':'PASS','counts':result['counts'],
                      'scientific_sha256':{k:digest(out/f'{k}.json') for k in ('study','audit')}}))


if __name__=='__main__':
    main()
