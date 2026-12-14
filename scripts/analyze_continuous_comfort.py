"""Exact-rational readback and bounded table export for continuous comfort v1."""

import argparse
from collections import Counter
import csv
from fractions import Fraction as F
import hashlib
import io
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
STAGE=ROOT/'successors/continuous-comfort-v1.0.1'
OUT=ROOT/'docs/results/2026/11-18'
FREEZE='27f91c19a52078cd0c4dfd6219bbc042425b7aa1098841fcc4a2f9dfa81c80b1'
STUDY='6548efd120ca9fed9be6eedfc918560e8eec5428bb053f2edb798fbf9c08f49a'
QUANTITIES=('comfort_Kh','violation_h','maximum_deviation_K','final_temperature_c',
            'thermal_change_kWh','zone_input_kWh','envelope_exchange_kWh','balance_residual_kWh')


def load(path):return json.loads(path.read_bytes())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze(data):
    checks=0
    def require(condition,message):
        nonlocal checks
        checks+=1
        if not condition:raise ValueError(message)
    require(data['status']=='PASS' and data['scheduled_rows']==len(data['rows'])==1296,'incomplete source matrix')
    require(len({r['run_id'] for r in data['rows']})==1296,'duplicate source identity')
    admitted=[];excluded=[];lower_differences=[];upper_differences=[];ratios=[];gaps=[]
    for row in data['rows']:
        if row['use_case']=='process':
            require(row['status']=='NOT_APPLICABLE' and 'bounds' not in row,'process metric fabricated')
            excluded.append(row);continue
        require(row['status']=='PASS' and row['interval_count']==24,'admitted source failed or phase omitted')
        require(set(row['bounds'])==set(QUANTITIES),'metric omitted')
        boxes={}
        for key,value in row['bounds'].items():
            a,z=map(F,value);require(a<=z,'unordered bound');boxes[key]=(a,z)
        for key in ('comfort_Kh','violation_h','maximum_deviation_K'):
            a,z=boxes[key];require(a>=0 and z-a<=F(1,10**10),'nonnegative metric or width gate failed')
        require(boxes['violation_h'][1]<=24,'violation exceeds occupied horizon')
        require(boxes['balance_residual_kWh'][0]<=0<=boxes['balance_residual_kWh'][1],'zone balance excludes zero')
        thermal=boxes['thermal_change_kWh'];inputs=boxes['zone_input_kWh'];environment=boxes['envelope_exchange_kWh']
        require(thermal[0]-inputs[1]-environment[1]<=0<=thermal[1]-inputs[0]-environment[0],'aggregate thermal identity excludes zero')
        a,z=map(F,row['maximum_source_endpoint_gap_K']);require(0<=a<=z<=F(1,10**9),'native endpoint mismatch')
        gaps.append(z)
        lo,hi=boxes['comfort_Kh'];old=F(row['legacy_comfort_Kh']);guard=F(1,10**12)
        relation='above_legacy' if lo-guard>old else 'below_legacy' if hi+guard<old else 'overlaps_guard'
        require(row['legacy_relation']==relation,'legacy comparison changed')
        screen='PASS' if hi<=F(1,10**6) else 'FAIL' if lo>F(1,10**6) else 'INDETERMINATE'
        require(row['continuous_comfort_screen']==screen,'continuous comfort diagnostic changed')
        require(row['legacy_comfort_screen']==('FAIL' if old>F(1,10**6) else 'PASS'),'legacy diagnostic changed')
        lower_differences.append(lo-old);upper_differences.append(hi-old)
        if relation=='below_legacy' and old>0:
            ratios.append({'run_id':row['run_id'],'lower_reduction_fraction':(old-hi)/old,'upper_reduction_fraction':(old-lo)/old})
        admitted.append(row)
    require(len(admitted)==data['admitted_rows']==864 and len(excluded)==data['not_applicable_rows']==432,'applicability denominator changed')
    counts={key:dict(sorted(Counter(r[key] for r in admitted).items())) for key in ('legacy_relation','continuous_comfort_screen','legacy_comfort_screen','source_status')}
    faults={fault:{'admitted':sum(r['fault']==fault for r in admitted),
                   'legacy_relations':dict(sorted(Counter(r['legacy_relation'] for r in admitted if r['fault']==fault).items()))}
            for fault in sorted({r['fault'] for r in admitted})}
    largest=max(ratios,key=lambda r:r['lower_reduction_fraction']) if ratios else None
    if largest:largest={k:float(v) if isinstance(v,F) else v for k,v in largest.items()}
    return {'status':'PASS','source_rows':1296,'admitted_building_rows':864,'not_applicable_process_rows':432,
            'building_intervals':20736,'exact_rational_grouped_readback_predicates':checks,'counts':counts,'by_fault':faults,
            'display_continuous_minus_legacy_range_Kh':[float(min(lower_differences)),float(max(upper_differences))],
            'display_largest_fractional_reduction':largest,'display_max_source_endpoint_gap_K':float(max(gaps)),
            'comfort_only_screen_changes':sum(r['continuous_comfort_screen']!=r['legacy_comfort_screen'] for r in admitted),
            'source_overall_statuses_edited':False,'physical_validation':False,'new_holdout':False}


def table(data):
    fields=['run_id','use_case','regime','world','fault','architecture','controller','source_status','status','legacy_comfort_Kh',
            'legacy_relation','continuous_comfort_screen','legacy_comfort_screen']
    fields += [key+'_'+side for key in QUANTITIES for side in ('lo','hi')]
    buffer=io.StringIO(newline='');writer=csv.DictWriter(buffer,fieldnames=fields,lineterminator='\n');writer.writeheader()
    for row in data['rows']:
        record={key:row.get(key,'') for key in fields[:13]}
        if row['status']=='PASS':record.update({key+'_'+side:row['bounds'][key][j] for key in QUANTITIES for j,side in enumerate(('lo','hi'))})
        writer.writerow(record)
    encoded=buffer.getvalue().encode();read=list(csv.DictReader(io.StringIO(encoded.decode())));checks=0
    if len(read)!=1296:raise ValueError('CSV omitted source row')
    for actual,row in zip(read,data['rows']):
        if actual['run_id']!=row['run_id']:raise ValueError('CSV identity changed')
        for key in QUANTITIES:
            for j,side in enumerate(('lo','hi')):
                value=actual[key+'_'+side]
                if row['status']=='PASS':
                    if F(value)!=F(row['bounds'][key][j]):raise ValueError('CSV endpoint changed')
                elif value!='':raise ValueError('CSV imputed process result')
                checks+=1
    return encoded,checks


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    if sha(STAGE/'freeze.json')!=FREEZE or sha(STAGE/'results/study.json')!=STUDY:raise ValueError('external frozen outcome differs')
    data=load(STAGE/'results/study.json');result=analyze(data);csv_data,count=table(data);result['CSV_endpoint_or_nonapplicable_blank_readbacks']=count
    previous=load(ROOT/'successors/continuous-comfort-v1/results/study.json')
    if len(previous['rows'])!=len(data['rows']):raise ValueError('previous matrix differs')
    for old,new in zip(previous['rows'],data['rows']):
        if old['run_id']!=new['run_id'] or old.get('bounds')!=new.get('bounds'):raise ValueError('metadata correction changed functional outcomes')
    result['all_original_functional_bounds_unchanged']=True
    for path,content in ((OUT/'continuous-comfort-analysis.json',(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()),
                         (OUT/'continuous-comfort.csv',csv_data)):
        if args.check:
            if path.read_bytes()!=content:raise ValueError('analysis/table changed:'+str(path))
        else:
            with path.open('xb') as stream:stream.write(content)
    print(json.dumps(result))


if __name__=='__main__':main()
