"""Complete exact source/accounting tables and outward display bounds."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys
OWNER=Path(__file__).resolve().parents[1]; STAGE=OWNER/'successors/nist-boundary-parity-v1'; OUT=OWNER/'docs/results/2026/11-20'
sys.path.insert(0,str(STAGE)); import record; import audit
FREEZE='b1bfce489977673672e283c5360761e97cdf99bf1d2f1636281d2290052ad520'
STUDY='259caff46ce12e62955287bc109c333aac812640fc9976ccf93a2e3487b8a05b'
AUDIT='bce0b556b3902a4c452f6199dce71238bda3e385393944e27042a3adb2aa0b0f'
def flat(obj,prefix='',out=None):
    out={} if out is None else out
    if isinstance(obj,dict):
        for k,v in obj.items(): flat(v,prefix+'_'+k if prefix else k,out)
    elif isinstance(obj,list):
        if not obj: out[prefix]='[]'
        for i,v in enumerate(obj): flat(v,prefix+'_'+str(i),out)
    else: out[prefix]=obj
    return out
def csv_bytes(rows):
    columns=list(dict.fromkeys(k for r in rows for k in r)); stream=io.StringIO(newline='')
    writer=csv.DictWriter(stream,fieldnames=columns,lineterminator='\n'); writer.writeheader(); writer.writerows(rows)
    return stream.getvalue().encode(),[{k:r.get(k,'') for k in columns} for r in rows]
def out6(pair):
    a,b=map(Q,pair); scale=10**6; low=a.numerator*scale//a.denominator; high=-((-b.numerator*scale)//b.denominator)
    def show(n): return ('-' if n<0 else '')+str(abs(n)//scale)+'.'+str(abs(n)%scale).zfill(6)
    return [show(low),show(high)]
def analyze():
    p=record.checked(FREEZE)
    if record.sha(STAGE/'results/study.json')!=STUDY or record.sha(STAGE/'results/audit.json')!=AUDIT: raise ValueError('external outcome identity')
    s=record.load(STAGE/'results/study.json'); independently=audit.verify(s,FREEZE,STUDY)
    if record.encoded(independently)!=(STAGE/'results/audit.json').read_bytes(): raise ValueError('full audit parity')
    tables={}
    for key in ['comparisons','annual_checks','boundary_cards','period_contrasts','calendar_cards']:
        rows=[]
        for card in s[key]:
            obj={k:v for k,v in card.items() if k!='components'}
            for k,v in card.items():
                if k.endswith('_box_kWh') or k=='relative_decrease_box': obj[k+'_out6']=out6(v)
            rows.append(flat(obj))
        tables['nist-boundary-parity-'+key.replace('_','-')+'.csv']=rows
    components=[]
    for card in s['boundary_cards']:
        for c in card['components']:
            components.append(flat({**{k:card[k] for k in ['boundary_id','aggregation_basis','year']},**c,'box_kWh_out6':out6(c['box_kWh'])}))
    tables['nist-boundary-parity-components.csv']=components
    t3,n3,t6,n6=audit.source(p); source=[]
    for label,tokens,scaled in [('Table3',t3,n3),('Table6',t6,n6)]:
        for (metric,y),values in tokens.items():
            for m,token in values.items():
                source.append({'table':label,'metric':metric,'year':y,'month':m,'token':token,'status':'NORMALIZED_PRINTED_NUMERIC',
                    'exact_value':str(Q(token)),'scaled_integer':scaled[metric,y][m],'scale':100 if metric.startswith('COP_') else 10,'unit':'1' if metric.startswith('COP_') else 'kWh'})
    for m in p['months']+['Annual']:
        source.append({'table':'Table3','metric':'E_WHD_kWh','year':'Y1','month':m,'token':'NA','status':'STRUCTURAL_NOT_USED_BY_SOURCE',
            'exact_value':'','scaled_integer':'','scale':'','unit':'kWh'})
    tables['nist-boundary-parity-source-cells.csv']=source
    payloads={}
    for name,rows in tables.items(): payloads[name],tables[name]=csv_bytes(rows)
    displays=[]
    for r in s['period_contrasts']:
        a,b=[next(c for c in s['boundary_cards'] if c['boundary_id']==r['boundary_id'] and c['aggregation_basis']==r['aggregation_basis'] and c['year']==y) for y in ['Y1','Y2']]
        displays.append({k:r[k] for k in ['boundary_id','aggregation_basis','nominal_decrease_kWh','nominal_relative_decrease']}|
            {'Y1_kWh':a['nominal_kWh'],'Y2_kWh':b['nominal_kWh'],'nominal_relative_decrease_percent_out6':out6([100*Q(r['nominal_relative_decrease'])]*2),
             'decrease_box_kWh_out6':out6(r['decrease_box_kWh']),'relative_decrease_percent_box_out6':out6([100*Q(v) for v in r['relative_decrease_box']])})
    result={'version':record.VERSION,'status':'PASS','pins':{'freeze':FREEZE,'study':STUDY,'audit':AUDIT},'counts':s['counts'],
        'unreconciled_under_declared_model':[c for c in s['comparisons'] if c['status']=='BOXES_DISJOINT'],
        'period_displays':displays,'CSV':{n:{'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'rows':len(tables[n])} for n,b in payloads.items()},
        'CSV_rows':sum(len(rows) for rows in tables.values()),'CSV_cells':sum(len(r) for rows in tables.values() for r in rows),
        'source_assessors':1,'original_publisher_body_bytes_preserved':False,'visual_source_review_performed':False,
        'independent_human_source_review':'PENDING','rights_redistribution_review':'PENDING','physical_validation':False,'causal_savings':False,
        'scope':'Every selected cell and accounting card retained. Conditional representation boxes,not metrology or physical validation. Selected electrical groups,not demonstrated exhaustive whole HVAC/building boundaries.'}
    return result,tables,payloads
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--check',action='store_true'); a=parser.parse_args()
    obj,tables,payloads=analyze(); payloads['nist-boundary-parity-analysis.json']=record.encoded(obj)
    for n,b in payloads.items():
        if a.check:
            if (OUT/n).read_bytes()!=b: raise ValueError('analysis readback:'+n)
        else:
            with (OUT/n).open('xb') as stream: stream.write(b)
    print({'status':'PASS','tables':{n:len(v) for n,v in tables.items()},'CSV_rows':obj['CSV_rows'],'CSV_cells':obj['CSV_cells']})
