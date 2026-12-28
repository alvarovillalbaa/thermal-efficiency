"""Exact finite-start case tables and complete declared denominator summaries."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/finite-start-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import record
FREEZE='67ddf611b1e74d889913e94808fed6dffd3505503cfd59acae6254afc33bde79'
STUDY='c85190463a9dd3b1fad5961a9f2f73e44c8254fd96db3856719a82b4238a661a'
AUDIT='cb0cccba905a1bf143e84b8859f05414b9c586e4519bb568493fb1d51af03fe3'


def csv_bytes(rows):
    f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows);return f.getvalue().encode()


def outward6(pair):
    lo,hi=map(Q,pair);scale=10**6
    a=lo.numerator*scale//lo.denominator;b=-((-hi.numerator*scale)//hi.denominator)
    def show(n):return ('-' if n<0 else '')+str(abs(n)//scale)+'.'+str(abs(n)%scale).zfill(6)
    return [show(a),show(b)]


def analyze():
    record.checked(FREEZE);assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    s=record.load(STAGE/'results/study.json');cases=[];witnesses=[];summaries=[]
    for r in s['cases']:
        row={k:r[k] for k in ['case_id','source_case_id','air_c','amplitude_K','initial_half_width_K','minimum_on_h','minimum_off_h','period_h','duty','steady_status','status','scheduled_holds']}
        row['continuous_cover_leaves']=r.get('continuous_cover_leaves','');row['violation_time_h']=r.get('witness',{}).get('time_h','');cases.append(row)
        if r['status']=='VIOLATION_WITNESS':
            w=r['witness'];witnesses.append({'case_id':r['case_id'],'hold_index':r['hold_index'],'time_h_exact':w['time_h'],
                'lower_phase_envelope_lo_c':w['lower_phase_envelope_c'][0],'lower_phase_envelope_hi_c':w['lower_phase_envelope_c'][1],
                'upper_phase_envelope_lo_c':w['upper_phase_envelope_c'][0],'upper_phase_envelope_hi_c':w['upper_phase_envelope_c'][1]})
    for r in s['summaries']:
        summaries.append({k:r[k] for k in ['amplitude_K','initial_half_width_K','cases']}|{k:r['statuses'].get(k,0) for k in ['CERTIFIED_ALL_PHASES','VIOLATION_WITNESS','UNRESOLVED']}|
            {k:r[k] for k in ['steady_feasible_but_start_violates','steady_infeasible_but_finite_start_certified']})
    tables={'finite-start-cases.csv':cases,'finite-start-witnesses.csv':witnesses,'finite-start-summaries.csv':summaries};payloads={n:csv_bytes(rows) for n,rows in tables.items()}
    first=next(r for r in s['cases'] if r['amplitude_K']=='0' and r['initial_half_width_K']=='0' and r['steady_status']=='FEASIBLE' and r['status']=='VIOLATION_WITNESS')
    example={'selection':'First source-ordered zero-amplitude,exact-initial-state case that passed steady comfort but has a finite-start violation.',
        'case_id':first['case_id'],'period_h_exact':first['period_h'],'duty_exact':first['duty'],'time_h_exact':first['witness']['time_h'],
        'upper_phase_envelope_c_exact':first['witness']['upper_phase_envelope_c'],'upper_phase_envelope_c_out6':outward6(first['witness']['upper_phase_envelope_c'])}
    result={'version':record.VERSION,'status':'PASS','pins':{'freeze':FREEZE,'study':STUDY,'audit':AUDIT},'counts':s['counts'],'summaries':summaries,'worked_example':example,
        'steady_feasible_start_violations':sum(r['steady_feasible_but_start_violates'] for r in s['summaries']),
        'CSV':{n:{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'rows':len(tables[n])} for n,raw in payloads.items()},
        'new_measurements':0,'physical_validation':False,'energy_or_savings_claim':False,'scope':'Continuous first48h comfort at fixed Lmin,on at zero,authored actual initial bands and unknown fixed weather phase. No infinite-time,period-family or physical equipment inference.'}
    return result,tables,payloads


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args();obj,tables,payloads=analyze();payloads['finite-start-analysis.json']=record.encoded(obj)
    for n,b in payloads.items():
        if a.check:assert (OUT/n).read_bytes()==b,n
        else:
            with (OUT/n).open('xb') as f:f.write(b)
    print({'status':'PASS','tables':{n:len(v) for n,v in tables.items()},'CSV_cells':sum(len(r) for rows in tables.values() for r in rows),'worked_example':obj['worked_example']})
