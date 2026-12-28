"""Separate month-oriented intake and scaled-integer accounting reconstruction."""
import argparse
from collections import Counter
import csv
from datetime import date
from decimal import Decimal
from fractions import Fraction as Q
import json
import sys
import record
def need(value,message):
    if not value: raise ValueError(message)
def source(p):
    record.parent(); months=p['months']; metrics=p['table3_metrics']; tokens3={}; ints3={}; nas=0
    with (record.HERE/'table3-months.csv').open(newline='') as stream:
        rows=list(csv.reader(stream))
    need(rows[0]==['year','month',*metrics] and len(rows)==27,'Table3month header/cardinality')
    expected=[(y,m) for y in p['years'] for m in months+['Annual']]
    for row,(y,m) in zip(rows[1:],expected,strict=True):
        need(row[:2]==[y,m] and len(row)==8,'Table3month identity')
        for metric,value in zip(metrics,row[2:],strict=True):
            if metric=='E_WHD_kWh' and y=='Y1': need(value=='NA','typed structural NA'); nas+=1; continue
            n=Decimal(value)*10; need(n==n.to_integral_value() and n>=0,'Table3decikWh token')
            tokens3.setdefault((metric,y),{})[m]=value; ints3.setdefault((metric,y),{})[m]=int(n)
    parent_metrics=record.load(record.PARENT/'protocol.json')['metrics']; tokens6={}; ints6={}
    with (record.PARENT/'table6-pdf.csv').open(newline='') as stream: rows=list(csv.reader(stream))
    need(rows[0]==['year','month','Q_heat_kWh','E_heat_kWh','R_heat_kWh','COP_heat','Q_cool_kWh','E_cool_kWh','COP_cool'] and len(rows)==25,'Table6month coverage')
    for row,(y,m) in zip(rows[1:],[(y,m) for y in p['years'] for m in months],strict=True):
        need(row[:2]==[y,m] and len(row)==9,'Table6month identity')
        for metric,value in zip(rows[0][2:],row[2:],strict=True):
            scale=100 if metric.startswith('COP_') else 10; n=Decimal(value)*scale
            need(n==n.to_integral_value() and n>=0,'Table6scaled decimal')
            tokens6.setdefault((metric,y),{})[m]=value; ints6.setdefault((metric,y),{})[m]=int(n)
    for path,wanted,columns in [(record.HERE/'table3-rows.tsv',tokens3,months+['Annual']),(record.PARENT/'table6-pmc.tsv',tokens6,months)]:
        lines=path.read_text().splitlines(); need(lines[0].split('\t')==['metric','year',*columns],'row-oriented lexical header'); seen=set()
        for line in lines[1:]:
            row=line.split('\t'); need(len(row)==len(columns)+2,'row-oriented cells'); key=row[0],row[1]
            need(key not in seen and key in wanted,'unique row-oriented identity'); seen.add(key)
            need(dict(zip(columns,row[2:],strict=True))==wanted[key],'every source literal agrees across normalized orientations')
        need(seen==set(wanted),'all source rows retained')
    need(set(tokens3)=={(m,y) for m in metrics for y in p['years'] if (m,y)!=('E_WHD_kWh','Y1')},'selected Table3metrics')
    need(set(tokens6)=={(m,y) for m in parent_metrics for y in p['years']},'all old Table6metrics')
    need(sum(len(v) for v in tokens3.values())==143 and sum(len(v) for v in tokens6.values())==168 and nas==13,'all311numeric/13structural source cells')
    return tokens3,ints3,tokens6,ints6
def interval(n): return [Q(max(0,2*n-1),20),Q(2*n+1,20)]
def classify(lo,hi): return 'BOXES_DISJOINT' if lo>0 or hi<0 else 'BOXES_OVERLAP'
def reconstruct(pin,p):
    t3,n3,t6,n6=source(p); review=record.load(record.HERE/'source-review.json'); months=p['months']; calendars=[]
    for y in p['years']:
        for m in months:
            month={'Jan':1,'Feb':2,'Mar':3,'Apr':4,'May':5,'Jun':6,'Jul':7,'Aug':8,'Sep':9,'Oct':10,'Nov':11,'Dec':12}[m]
            year=(2013 if month>6 else 2014) if y=='Y1' else (2016 if month==1 else 2015)
            first=date(year,month,1); next_month=date(year+1,1,1) if month==12 else date(year,month+1,1); days=(next_month-first).days
            raw=review['reported_gap_dates'].get(y+':'+m,[]); gaps=[date.fromisoformat(v) for v in raw]
            need(len(gaps)==len(set(gaps)) and all(first<=g<next_month for g in gaps) and len(gaps)<days,'reported-day calendar identity')
            calendars.append({'year':y,'month':m,'calendar_year':year,'calendar_month':month,'full_month_days':days,
                'reported_missing_dates':raw,'reported_gap_day_count':len(gaps),'modeled_proration_factor':Q(days,days-len(gaps))})
    dates={(c['year'],c['month']):c for c in calendars}; comparisons=[]
    for metric in p['matched_metrics']:
        for y in p['years']:
            for m in months:
                a,b=n3[metric,y][m],n6[metric,y][m]; c=dates[y,m]; f=c['modeled_proration_factor']; al,ah=interval(a); bl,bh=interval(b); bl*=f; bh*=f
                lower,upper=al-bh,ah-bl
                comparisons.append({'metric':metric,'year':y,'month':m,'gap_class':'REPORTED_GAP_HYPOTHESIS' if c['reported_gap_day_count'] else 'NO_REPORTED_GAP',
                    'table3_token':t3[metric,y][m],'table6_token':t6[metric,y][m],'raw_residual_kWh':Q(a-b,10),'modeled_proration_factor':f,
                    'modeled_table6_kWh':Q(b,10)*f,'table3_box_kWh':[al,ah],'modeled_table6_box_kWh':[bl,bh],
                    'modeled_residual_kWh':Q(a,10)-Q(b,10)*f,'residual_box_kWh':[lower,upper],'status':classify(lower,upper)})
    annual=[]
    for metric in p['table3_metrics']:
        for y in p['years']:
            if (metric,y) not in n3: continue
            values=[n3[metric,y][m] for m in months]; a=n3[metric,y]['Annual']; total=sum(values); left=sum(max(0,2*v-1) for v in values); right=sum(2*v+1 for v in values)
            al,ah=interval(a); lo,hi=al-Q(right,20),ah-Q(left,20)
            annual.append({'metric':metric,'year':y,'sum_months_kWh':Q(total,10),'printed_annual_kWh':Q(a,10),'printed_minus_sum_kWh':Q(a-total,10),
                'sum_month_boxes_kWh':[Q(left,20),Q(right,20)],'printed_annual_box_kWh':[al,ah],'residual_box_kWh':[lo,hi],'status':classify(lo,hi)})
    boundaries=[]
    for basis in p['aggregation_bases']:
        for spec in p['boundaries']:
            for y in p['years']:
                components=[]
                for metric in spec['metrics']:
                    if (metric,y)==('E_WHD_kWh','Y1'):
                        components.append({'metric':metric,'status':'STRUCTURAL_NOT_USED_BY_SOURCE','nominal_kWh':Q(0),'box_kWh':[Q(0),Q(0)]}); continue
                    values=[n3[metric,y][m] for m in months] if basis=='SUM_REPORTED_MONTHS' else [n3[metric,y]['Annual']]
                    components.append({'metric':metric,'status':'REPORTED_COMPONENT','nominal_kWh':Q(sum(values),10),
                        'box_kWh':[Q(sum(max(0,2*v-1) for v in values),20),Q(sum(2*v+1 for v in values),20)]})
                lo=sum(c['box_kWh'][0] for c in components); hi=sum(c['box_kWh'][1] for c in components)
                boundaries.append({'boundary_id':spec['id'],'aggregation_basis':basis,'year':y,'components':components,
                    'nominal_kWh':sum(c['nominal_kWh'] for c in components),'box_kWh':[lo,hi],'complete_HVAC_boundary':False,'COP_computed':False})
    contrasts=[]
    for basis in p['aggregation_bases']:
        for spec in p['boundaries']:
            a,b=[next(c for c in boundaries if c['boundary_id']==spec['id'] and c['aggregation_basis']==basis and c['year']==y) for y in p['years']]
            al,ah=a['box_kWh']; bl,bh=b['box_kWh']; need(al>0,'positive Y1denominator')
            contrasts.append({'boundary_id':spec['id'],'aggregation_basis':basis,'nominal_decrease_kWh':a['nominal_kWh']-b['nominal_kWh'],
                'decrease_box_kWh':[al-bh,ah-bl],'nominal_relative_decrease':(a['nominal_kWh']-b['nominal_kWh'])/a['nominal_kWh'],
                'relative_decrease_box':[(al-bh)/al,(ah-bl)/ah],'causal_savings':False})
    counts={'new_table3_numeric_cells':143,'parent_table6_numeric_cells_reopened':168,'selected_unique_numeric_cells':311,'structural_NA_fields':13,
        'facility_calendar_month_records':24,'reported_gap_months':sum(c['reported_gap_day_count']>0 for c in calendars),'matched_comparisons':96,
        'comparison_statuses':dict(Counter(c['status'] for c in comparisons)),'non_gap_statuses':dict(Counter(c['status'] for c in comparisons if c['gap_class']=='NO_REPORTED_GAP')),
        'gap_month_statuses':dict(Counter(c['status'] for c in comparisons if c['gap_class']=='REPORTED_GAP_HYPOTHESIS')),
        'annual_checks':11,'annual_statuses':dict(Counter(c['status'] for c in annual)),'boundary_cards':12,'period_contrasts':6}
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'parent_study_sha256':record.PINS['results/study.json'],'parent_audit_sha256':record.PINS['results/audit.json'],
        'source_review_sha256':record.sha(record.HERE/'source-review.json'),'source_assessors':1,'counts':counts,'calendar_cards':calendars,
        'actual_chronology_by_year':{y:[c['month'] for c in sorted((c for c in calendars if c['year']==y),key=lambda c:(c['calendar_year'],c['calendar_month']))] for y in p['years']},
        'comparisons':comparisons,'annual_checks':annual,'boundary_cards':boundaries,'period_contrasts':contrasts,'unit_roles':p['unit_roles'],'limits':p['limits'],
        'new_measurements':0,'new_facilities':0,'original_publisher_body_bytes_preserved':False,'hourly_data_acquired':False,'visual_source_review_performed':False,
        'independent_human_source_review':'PENDING','rights_redistribution_review':'PENDING','measurement_uncertainty_identified':False,
        'physical_validation':False,'native_model_calibration':False,'causal_cross_year_savings':False,'operating_authority':'none'}
def verify(report,pin,study_sha):
    p=record.checked(pin); need('primary' not in sys.modules and 'study' not in sys.modules,'primary parser/model imported')
    expected=reconstruct(pin,p); need(report==record.pack(expected),'complete source/calendar/accounting/boundary/claim matrix differs')
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,'summary':expected['counts'],
        'independent_numeric_cell_parities':311,'structural_NA_checks':13,'calendar_cards_rebuilt':24,'exact_cross_table_comparisons':96,
        'annual_checks_rebuilt':11,'boundary_cards_rebuilt':12,'period_contrasts_rebuilt':6,
        'primary_parser_or_model_imported':False,'shared_source_assessor_Fraction_written_accounting_and_serialization':True,
        'formal_proof_checker':False,'physical_validation':False,'original_publisher_body_bytes_preserved':False,'independent_human_source_review':'PENDING'}
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['capture','replay']); parser.add_argument('--freeze-sha256',required=True); parser.add_argument('--study-sha256',required=True); parser.add_argument('--audit-sha256'); a=parser.parse_args()
    need(record.sha(record.HERE/'results/study.json')==a.study_sha256,'external study identity')
    if a.mode=='capture': record.write(record.HERE/'results/first-audit-attempt.json',{'freeze_sha256':a.freeze_sha256,'study_sha256':a.study_sha256,'preserve_on_failure':True})
    result=verify(record.load(record.HERE/'results/study.json'),a.freeze_sha256,a.study_sha256); path=record.HERE/'results/audit.json'
    if a.mode=='capture': record.write(path,result)
    elif record.sha(path)!=a.audit_sha256 or path.read_bytes()!=record.encoded(result): raise ValueError('exact audit replay differs')
    print(json.dumps({'status':'PASS','sha256':record.sha(path),'summary':result['summary']},sort_keys=True))
