"""Replay and compare conditional room-temperature endpoint forecasts."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from rollout import Edge, HOUR, features, recursive, supported

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent / 'nist-hvac-forecast-v1'
sys.path.insert(0,str(PARENT))
from regression import fit, prediction
sys.path.pop(0)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value,default=str,sort_keys=True,separators=(',',':'))+'\n').encode()


def load_parent_module(name):
    spec = importlib.util.spec_from_file_location(f'hourly_hvac_{name}',PARENT/f'{name}.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def bind(p):
    for file,expected in p['parent_files_sha256'].items():
        need(digest(PARENT/file)==expected,f'unchanged parent {file}')
    for file,expected in load(PARENT/'freeze.json')['files_sha256'].items():
        need(digest(PARENT/file)==expected,f'unchanged frozen parent {file}')
    need(digest(OWNER/'docs/results/2026/11-25/nist-hvac-forecast-verification.json')==
         p['parent_owner_receipt_sha256'],'accepted parent verification')
    report,audit = (load(PARENT/'results'/f'{name}.json') for name in ('study','audit'))
    frozen = digest(PARENT/'freeze.json')
    need(report['status']==audit['status']=='PASS' and report['counts']==audit['counts'] and
         report['freeze_sha256']==audit['freeze_sha256']==frozen,'accepted one-hour experiment')
    parent = load_parent_module('run')
    design = load(PARENT/'protocol.json')
    prior,_,bodies,fields,reader = parent.bound(design)
    return parent,design,prior,bodies,fields,reader,report


def group_source(tables, current, earlier, parent):
    stamps = sorted(set().union(*tables.values()))
    rows = {name:{} for name in earlier['indoor_columns']}
    for start,stop in zip(stamps,stamps[1:]):
        if stop-start!=HOUR or not all(start in t and stop in t for t in tables.values()):
            continue
        first,last = ({k:t[s] for k,t in tables.items()} for s in (start,stop))
        for j,name in enumerate(rows):
            regime, result = parent.classify(first,last,j,current,earlier)
            if result is not None:
                x,_ = result
                rows[name][start] = Edge(first['indoor'][2][j],last['indoor'][2][j],first['outdoor'][2][0],
                                         x['power_kW'],x['supply_minus_return_K'],regime)
    return stamps,rows


def convert(card):
    return {'intercept_K':Q(card['intercept_K']), 'coefficients':{key:Q(v) for key,v in card['coefficients'].items()}}


def outcomes(path, parent, fitted):
    initial = path[0].room
    recent = [path[0]]*len(path)
    drivers = (('hold',recent),('measured',path))
    forecast = {'persistence':initial}
    for arm in fitted:
        forecast[f'direct_{arm}'] = initial+prediction(fitted[arm],features(path[0]))
        for label, forcing in drivers:
            forecast[f'recursive_{label}_{arm}'] = recursive(parent[arm],initial,forcing)
    return {key:v-path[-1].target for key,v in forecast.items()}


def scores(records, arms):
    samples = len(records)
    results = {}
    for arm in arms:
        if samples:
            values = [row[arm] for row in records]
            delta = [abs(x)-abs(row['persistence']) for x,row in zip(values,records,strict=True)]
            results[arm] = {'MAE_K':sum(map(abs,values))/samples,'bias_K':sum(values)/samples,
                            'maximum_K':max(map(abs,values)),'wins':sum(d<0 for d in delta),
                            'losses':sum(d>0 for d in delta),'ties':sum(d==0 for d in delta)}
    return {'windows':samples,'errors':results}


def exact_hour_parity(old, one_hour):
    need(one_hour['training_windows']==old['training_pairs'] and one_hour['pooled']['windows']==old['pooled']['pairs'],
         'same complete one-hour training and evaluation')
    checks = one_hour['pooled']['errors']
    for arm,ancestor in (('gradient','gradient'),('hvac','both')):
        need(one_hour['direct_fits'][arm]==convert(old['fits'][ancestor]), 'same one-hour fit')
        for key in ('MAE_K','bias_K','maximum_K'):
            expected = Q(old['pooled']['metrics'][ancestor][key])
            need(all(checks[tag][key]==expected for tag in (f'direct_{arm}',f'recursive_hold_{arm}',f'recursive_measured_{arm}')),
                 'exact measured one-hour score parity')
    need(checks['persistence']['MAE_K']==Q(old['pooled']['metrics']['persistence']['MAE_K']),
         'exact persistence score parity')


def evaluate(p, pin, design, report, stamps, edges, partitions):
    source_arms = {'gradient':'gradient','hvac':'both'}
    by_room = {}
    counts = {'joined_hours':len(stamps),'rooms':len(edges),'horizons':len(p['horizons_hours']),
              'training_windows':0,'test_windows':0,'scored_endpoints':0}
    need(len(stamps)==report['counts']['joined_hours'],'same registered hourly time universe')
    for name, observed in edges.items():
        original = report['rooms'][name]
        saved = {tag:convert(original['fits'][k]) for tag,k in source_arms.items()}
        periods, ledger, tape = supported(stamps,observed,partitions,p['horizons_hours'],encoded)
        rooms = {}
        for h in p['horizons_hours']:
            training,testing = periods[h,'train'],periods[h,'test']
            need(training and testing,'complete registered train and test horizons')
            examples = [(features(path[0]),path[-1].target-path[0].room) for _,path in training]
            fitted = {tag:fit(examples,design['features'][k]) for tag,k in source_arms.items()}
            errors = [(status,outcomes(path,saved,fitted)) for status,path in testing]
            rooms[str(h)] = {'training_windows':len(training),'direct_fits':fitted,
                             'pooled':scores([v for _,v in errors],p['models']),
                             'regimes':{status:scores([v for k,v in errors if k==status],p['models'])
                                        for status in ('all_low','all_high','threshold_crossing')}}
            counts['test_windows'] += len(testing)
            counts['training_windows'] += len(training)
        exact_hour_parity(original,rooms['1'])
        by_room[name] = {'horizons':rooms,'window_dispositions':ledger,'window_tape_sha256':tape}
    counts['scored_endpoints'] = counts['test_windows']*len(p['models'])
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':counts,'rooms':by_room}


def main():
    from independent import audit

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay','preflight'))
    cli.add_argument('--freeze-sha256')
    args = cli.parse_args()
    p = load(HERE/'protocol.json')
    parent,design,prior,bodies,fields,reader,report = bind(p)
    if args.mode=='preflight':
        print(json.dumps({'status':'PASS','source_hours':report['counts']['joined_hours'],'horizons':p['horizons_hours']}))
        return
    pin,path = args.freeze_sha256,HERE/'freeze.json'
    need(digest(path)==pin,'externally bound successor')
    manifest = load(path)
    need(manifest['version']==p['version'] and manifest['before_first_calculation'],'registered protocol')
    for file,expected in manifest['files_sha256'].items():
        need(digest(HERE/file)==expected,f'unchanged frozen file {file}')
    capture, out = args.mode=='capture',HERE/'results'

    def retain(name,record):
        dest, blob = out/f'{name}.json',encoded(record)
        if capture:
            with dest.open('xb') as stream:
                stream.write(blob)
        else:
            need(dest.read_bytes()==blob,f'exact bytes for {name}')

    if capture:
        out.mkdir()
        retain('first-attempt',{'exclusive':True,'freeze_sha256':pin})
    tables = {name:reader.table(path,fields[name]) for name,path in bodies.items()}
    stamps,edges = group_source(tables,design,prior,parent)
    partitions = tuple(reader.instant(prior[k]) for k in ('start','cut','end'))
    result = evaluate(p,pin,design,report,stamps,edges,partitions)
    retain('study',result)
    retain('audit',audit(p,design,prior,bodies,fields,report,result))
    print(json.dumps({'status':'PASS','counts':result['counts'],
                      'scientific_sha256':{k:digest(out/f'{k}.json') for k in ('study','audit')}}))


if __name__=='__main__':
    main()
