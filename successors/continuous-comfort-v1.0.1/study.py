"""Frozen continuous comfort functional, independent audit and exact replay."""

import argparse
from dataclasses import asdict
from datetime import datetime
from functools import lru_cache
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'continuous-comfort-v1'))
import comfort as c
import reference as ref

HERE=Path(__file__).resolve().parent
OWNER=HERE.parents[1]
sys.path.insert(0,str(OWNER/'src'))
from thermal_efficiency.fixtures import scenario, plant

VERSION='en04/continuous-comfort/1.0.1'
FILES=('README.md','protocol.json','source-contract.json','study.py','deviation.json','tests/README.md','tests/unit/test_gap.py')
QUANTITIES=('comfort_Kh','violation_h','maximum_deviation_K','final_temperature_c',
            'thermal_change_kWh','zone_input_kWh','envelope_exchange_kWh','balance_residual_kWh')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('duplicate JSON key')
            result[key]=value
        return result
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def encoded(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def exclusive(path,value):
    path.parent.mkdir(exist_ok=True)
    with path.open('xb') as stream:stream.write(encoded(value))
    return sha(path)


def sources():
    contract=load(HERE/'source-contract.json')
    required={'results/main/ledger.json.gz','experiments/main-protocol.json','experiments/main-freeze.json',
              'src/thermal_efficiency/model.py','src/thermal_efficiency/fixtures.py','docs/references/model.md'}
    if not required<=set(contract['files']):raise ValueError('mandatory source omitted')
    for name,meta in contract['files'].items():
        path=(OWNER/name).resolve()
        if Path(name).is_absolute() or '..' in Path(name).parts or not path.is_relative_to(OWNER):raise ValueError('source escape')
        if sha(path)!=meta['sha256'] or path.stat().st_size!=meta['bytes']:raise ValueError('source drift:'+name)


def checked(freeze):
    if sha(HERE/'freeze.json')!=freeze:raise ValueError('external freeze differs')
    f=load(HERE/'freeze.json')
    if f['version']!=VERSION or set(f['files'])!=set(FILES):raise ValueError('freeze closure differs')
    for name,digest in f['files'].items():
        if sha(HERE/name)!=digest:raise ValueError('frozen file differs:'+name)
    sources();p=load(HERE/'protocol.json')
    if p['version']!=VERSION or p['scheduled_source_rows']!=1296 or p['expected_building_intervals']!=20736:raise ValueError('matrix registration differs')
    return p


def source_rows():
    p=load(HERE/'protocol.json')
    with gzip.open(OWNER/p['source_ledger'],'rb') as stream:data=stream.read(p['resource_caps']['decompressed_source_bytes']+1)
    if len(data)>p['resource_caps']['decompressed_source_bytes']:raise ValueError('source decompression budget exceeded')
    source=json.loads(data)
    protocol=load(OWNER/'experiments/main-protocol.json')
    expected={(use,regime,world,fault,arch,control) for use,regime,world,fault,arch,control in itertools.product(
        *(protocol[k] for k in ('use_cases','regimes','worlds','faults','architectures','controllers')))}
    keys=[tuple(row[k] for k in ('use_case','regime','world','fault','architecture','controller')) for row in source['rows']]
    if source['protocol_id']!='en04-main-v2' or len(keys)!=1296 or set(keys)!=expected:raise ValueError('source denominator/identity differs')
    if any(row['status']=='error' for row in source['rows']):raise ValueError('source error requires explicit successor policy')
    return source['rows']


@lru_cache(maxsize=1296)
def source_inputs(use,regime,world,fault,architecture):
    s,p=scenario(use,regime,world,fault),plant(architecture)
    native=(json.dumps({'plant':asdict(p),'scenario':asdict(s)},sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
    return s,hashlib.sha256(native).hexdigest()


def row_inputs(row):
    s,digest=source_inputs(*(row[k] for k in ('use_case','regime','world','fault','architecture')))
    if digest!=row['input_sha256'] or row['scenario_id']!=s.scenario_id or len(row['trace'])!=24:raise ValueError('source input or horizon differs')
    previous=None
    for k,(trace,forcing) in enumerate(zip(row['trace'],s.intervals)):
        if trace['start_utc']!=forcing['start_utc'] or trace['end_utc']!=forcing['end_utc']:raise ValueError('source forcing time differs')
        if any(trace[key]!=forcing[key] for key in ('outdoor_c','internal_kw')):raise ValueError('source held forcing differs')
        h=(datetime.fromisoformat(trace['end_utc'].replace('Z','+00:00'))-datetime.fromisoformat(trace['start_utc'].replace('Z','+00:00'))).total_seconds()/3600
        if h!=trace['dt_h'] or h!=1:raise ValueError('source duration differs')
        if trace['initial_temperature_c']!=(s.initial_c if previous is None else previous):raise ValueError('source state chain broken')
        previous=trace['temperature_c']
    return s


def arguments(s,trace,forcing):
    return (s.capacitance_kwh_k,s.conductance_kw_k,trace['outdoor_c'],trace['internal_kw'],
            trace['useful_heating_kw'],trace['useful_cooling_kw'],trace['dt_h'],s.lower_c,s.upper_c,forcing['occupied'])


def derived(bounds,legacy):
    lo,hi=map(c.D,bounds['comfort_Kh']);old=c.point(legacy)[0];guard=c.D('1e-12')
    relation='above_legacy' if c.LOW.subtract(lo,guard)>old else 'below_legacy' if c.HIGH.add(hi,guard)<old else 'overlaps_guard'
    threshold=c.D('1e-6');screen='PASS' if hi<=threshold else 'FAIL' if lo>threshold else 'INDETERMINATE'
    return {'legacy_relation':relation,'continuous_comfort_screen':screen,'legacy_comfort_screen':'FAIL' if old>threshold else 'PASS'}


def absolute_box(box):
    lo,hi=box
    if lo>hi:raise ValueError('unordered diagnostic input')
    return (max(c.D(0),lo,hi.copy_negate()),max(lo.copy_abs(),hi.copy_abs()))


def compute_row(row,audit=False):
    s=row_inputs(row)
    identity={k:row[k] for k in ('run_id','use_case','regime','world','fault','architecture','controller','input_sha256')}
    identity.update(source_status=row['status'],legacy_comfort_Kh=row['metrics']['comfort_kh'])
    if row['use_case']=='process':return {**identity,'status':'NOT_APPLICABLE','reason':'Source process service has no evolving zone-temperature trajectory.'},0
    start=c.point(s.initial_c);independent=ref.q(s.initial_c)
    total={key:c.ZERO for key in QUANTITIES};maximum=c.ZERO;gap=c.ZERO;nodes=terminal=checks=0
    ref_total={key:ref.ZERO for key in QUANTITIES};ref_max=ref.ZERO
    for trace,forcing in zip(row['trace'],s.intervals):
        args=arguments(s,trace,forcing);result=c.interval(start,*args)
        local={key:result['end'] if key=='final_temperature_c' else result[key] for key in QUANTITIES}
        if audit:
            other=ref.interval(independent,*args);other['final_temperature_c']=other['end']
            for key in QUANTITIES:
                if key=='balance_residual_kWh':continue
                if not local[key][0]<=other[key]<=local[key][1]:raise ValueError('independent phase outside enclosure:'+key)
                checks+=1
            if abs(other['balance_residual_kWh'])>c.D('1e-60'):raise ValueError('independent phase thermal residual')
            checks+=1
            for key in QUANTITIES:
                if key not in ('final_temperature_c','maximum_deviation_K'):ref_total[key]=ref.add(ref_total[key],other[key])
            ref_max=max(ref_max,other['maximum_deviation_K']);independent=other['end']
        for key in QUANTITIES:
            if key not in ('final_temperature_c','maximum_deviation_K'):total[key]=c.add(total[key],local[key])
        maximum=max(maximum[0],result['maximum_deviation_K'][0]),max(maximum[1],result['maximum_deviation_K'][1])
        delta=c.sub(result['end'],c.point(trace['temperature_c']))
        absolute=absolute_box(delta)
        gap=max(gap[0],absolute[0]),max(gap[1],absolute[1])
        nodes+=result['crossing_nodes'];terminal+=result['terminal_crossing_cells'];start=result['end']
    total['final_temperature_c']=start;total['maximum_deviation_K']=maximum
    for key in ('comfort_Kh','violation_h','maximum_deviation_K'):
        if c.HIGH.subtract(total[key][1],total[key][0])>c.D('1e-10'):raise ValueError('unresolved numerical width:'+key)
    if not 0<=gap[0]<=gap[1]<=c.D('1e-9'):raise ValueError('source endpoint agreement gate failed')
    if audit:
        ref_total['final_temperature_c']=independent;ref_total['maximum_deviation_K']=ref_max
        for key in QUANTITIES:
            if key=='balance_residual_kWh':continue
            if not total[key][0]<=ref_total[key]<=total[key][1]:raise ValueError('independent aggregate outside enclosure:'+key)
            checks+=1
        if abs(ref_total['balance_residual_kWh'])>c.D('1e-60'):raise ValueError('independent aggregate thermal residual')
        checks+=1
    bounds={k:c.dump(total[k]) for k in QUANTITIES}
    return {**identity,'status':'PASS','interval_count':24,'bounds':bounds,'maximum_source_endpoint_gap_K':c.dump(gap),
            'crossing_nodes':nodes,'terminal_crossing_cells':terminal,**derived(bounds,row['metrics']['comfort_kh'])},checks


def header(freeze):return {'version':VERSION,'freeze_sha256':freeze,'source_contract_sha256':sha(HERE/'source-contract.json'),
    'evidence_class':'authored_software_sensitivity','new_measurements':0,'new_holdout':False,'physical_validation':False,'operating_authority':'none'}


def capture(freeze):
    p=checked(freeze);rows=[];started=time.monotonic()
    for source in source_rows():
        try:
            if time.monotonic()-started>p['resource_caps']['capture_wall_seconds']:raise ValueError('capture wall budget exhausted')
            row,_=compute_row(source)
        except Exception as exc:row={'run_id':source['run_id'],'status':'FAIL','retained_failure':type(exc).__name__+':'+str(exc)}
        rows.append(row)
    passed=sum(r['status']=='PASS' for r in rows);excluded=sum(r['status']=='NOT_APPLICABLE' for r in rows)
    checked(freeze)
    return {**header(freeze),'status':'PASS' if passed==864 and excluded==432 else 'FAIL','scheduled_rows':len(rows),
            'admitted_rows':passed,'not_applicable_rows':excluded,'rows':rows}


def audit(freeze,study_sha):
    checked(freeze)
    if sha(HERE/'results/study.json')!=study_sha:raise ValueError('external study differs')
    result=load(HERE/'results/study.json')
    if result['status']!='PASS' or result['scheduled_rows']!=1296 or len(result['rows'])!=1296:raise ValueError('incomplete accepted matrix')
    checks=phases=exclusions=0
    for actual,source in zip(result['rows'],source_rows()):
        expected,count=compute_row(source,True)
        if actual!=expected:raise ValueError('primary readback differs:'+source['run_id'])
        checks+=count
        if actual['status']=='PASS':phases+=24
        else:exclusions+=1
    checked(freeze)
    return {**header(freeze),'status':'PASS','study_sha256':study_sha,'independent_numeric_comparisons':checks,
            'building_intervals':phases,'process_exclusions':exclusions,'primary_numeric_code_imported_by_reference':False,
            'shared_source_parser_and_written_physics':True,'reference':'Separate Decimal80 exp/log crossing and primitive,state carried without native endpoint resets.'}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('seal','capture','audit','replay','audit-replay'))
    for key in ('freeze','study','audit'):parser.add_argument('--'+key+'-sha256')
    args=parser.parse_args()
    if args.action=='seal':
        if (HERE/'results').exists():raise ValueError('first outcome exists')
        sources();print(exclusive(HERE/'freeze.json',{'version':VERSION,'files':{n:sha(HERE/n) for n in FILES}}));return
    checked(args.freeze_sha256);is_audit=args.action.startswith('audit');replay=args.action.endswith('replay')
    path=HERE/'results'/('independent.json' if is_audit else 'study.json')
    if replay and sha(path)!=(args.audit_sha256 if is_audit else args.study_sha256):raise ValueError('external replay outcome differs')
    if not replay:exclusive(HERE/'results'/('first-audit-attempt.json' if is_audit else 'first-capture-attempt.json'),vars(args))
    result=audit(args.freeze_sha256,args.study_sha256) if is_audit else capture(args.freeze_sha256)
    if replay:
        if path.read_bytes()!=encoded(result):raise ValueError('exact-byte replay differs')
    else:exclusive(path,result)
    print(json.dumps({'status':result['status'],'file':path.name,'sha256':sha(path)}),flush=True)
    if result['status']!='PASS':raise SystemExit(1)


if __name__=='__main__':main()

