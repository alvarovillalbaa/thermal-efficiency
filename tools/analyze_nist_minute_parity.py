"""Complete conditional-source tables without promoting a prefix into calibration."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as F
import hashlib
import io
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1];BASE=OWNER/'successors/nist-minute-parity-v1';STAGE=BASE/'reader-v1.0.2';OUT=OWNER/'docs/results/2026/11-21'
sys.path.insert(0,str(STAGE));import record
FREEZE='9459ddc20c20148b99c9214c0e16e76fc0eb19fa601e3459c9f0eb32301f6a01'
STUDY='7b3ea4584ef333d8bc6354fe5c45b24fbd52aa90cdfcbb07a1c08274d32e3c3e'
AUDIT='7c0dc63d2f775b527d810494adc0edd85d42366b9135bfc796cae309ad7b95b0'
STATUSES=['COMPATIBLE_UNDER_HYPOTHESIS','INCOMPATIBLE_UNDER_HYPOTHESIS','HOURLY_MISSING','WINDOW_UNAVAILABLE','NO_NUMERIC_MINUTES']


def tables(d):
    windows=[{**r,'source_rows':'|'.join(map(str,r['source_rows']))} for r in d['windows']]
    groups=[{**{k:r[k] for k in ['year','clock','temperature_map','numerical_model','slots','maximum_absolute_literal_delta']},
        **{'status_'+k:r['statuses'].get(k,0) for k in STATUSES},**{'mapped_temperature_'+k:r['mapped_temperature_statuses'].get(k,0) for k in STATUSES}} for r in d['groups']]
    auxiliary=[{'year':year,'source_row':row['source_row'],**row['lexemes']} for year,prefix in d['prefixes'].items() for row in prefix['auxiliary_lexemes']]
    return {'nist-minute-parity-roles.csv':d['roles'],'nist-minute-parity-windows.csv':windows,'nist-minute-parity-groups.csv':groups,
        'nist-minute-parity-units.csv':d['metadata_pairs'],'nist-minute-parity-auxiliary.csv':auxiliary}


def analyze():
    record.checked(FREEZE);assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    d=record.load(STAGE/'results/study.json');a=record.load(STAGE/'results/audit.json');assert a['status']=='PASS' and a['counts']==d['counts'] and a['study_sha256']==STUDY
    data=tables(d);raw={}
    for name,rows in data.items():
        f=io.StringIO(newline='');writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows);raw[name]=f.getvalue().encode()
    primary=[r for r in d['roles'] if r['clock']=='LEFT_CLOSED_START_LABEL' and r['temperature_map']=='IDENTITY' and r['numerical_model']=='BINARY64_MEAN_MODEL']
    assert len(primary)==60 and Counter(r['status'] for r in primary)==dict(COMPATIBLE_UNDER_HYPOTHESIS=48,HOURLY_MISSING=12)
    result={'status':'PASS','version':record.VERSION,'scientific_pins':dict(freeze=FREEZE,study=STUDY,audit=AUDIT),'counts':d['counts'],
        'start_identity_primary_slot_statuses':dict(Counter(r['status'] for r in primary)),'start_identity_maximum_absolute_literal_delta_by_year':{year:str(max(abs(F(r['hourly_minus_transformed_mean'])) for r in primary if r['year']==year and r['hourly_minus_transformed_mean'] is not None)) for year in ['Y1','Y2']},
        'start_temperature_cases_per_year':12,'both_alternative_temperature_maps_incompatible_for_all24_start_temperature_cases':all(r['status']=='INCOMPATIBLE_UNDER_HYPOTHESIS' for r in d['roles'] if r['clock']=='LEFT_CLOSED_START_LABEL' and r['channel'] in record.load(BASE/'protocol.json')['mapped_channels'] and r['temperature_map']!='IDENTITY'),
        'actual_prefix_rows':{year:x['complete_rows'] for year,x in d['prefixes'].items()},'auxiliary_cells_preserved':sum(x['auxiliary_cells'] for x in d['prefixes'].values()),
        'minute_offsets_literal_in_all_prefix_rows':all(x['offset_sources']==['LITERAL_MINUTE_OFFSET'] for x in d['prefixes'].values()),
        'all20minute_hour_metadata_unit_labels_agree':all(x['literal_units_agree'] for x in d['metadata_pairs']),
        'CSV_rows':{k:len(v) for k,v in data.items()},'CSV_cells':{k:sum(len(r) for r in v) for k,v in data.items()},'CSV_sha256':{k:hashlib.sha256(v).hexdigest() for k,v in raw.items()},
        'Git_lineage':d['lineage'],'new_source_body_bytes':record.load(BASE/'source/manifest.json')['body_bytes'],'empirical_identification_admission':'HOLD','physical_validation':False,'limits':d['limits']}
    return result,raw


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');args=p.parse_args();result,raw=analyze()
    for name,value in raw.items():
        if args.check:assert (OUT/name).read_bytes()==value
        else:
            with (OUT/name).open('xb') as f:f.write(value)
    path=OUT/'nist-minute-parity-analysis.json'
    if args.check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','CSV_rows':result['CSV_rows'],'CSV_cells':result['CSV_cells'],'start_identity':result['start_identity_primary_slot_statuses'],'admission':'HOLD'})
