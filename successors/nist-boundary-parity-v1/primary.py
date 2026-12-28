"""Primary row-oriented intake and exact conditional accounting."""
import calendar
from collections import Counter
import csv
from datetime import date
from fractions import Fraction as Q
import re
import record
NUMBER=re.compile(r'\d+(?:\.\d+)?\Z')
def source(p):
    record.parent(); months=p['months']; expected=[(metric,y) for metric in p['table3_metrics'] for y in p['years'] if (metric,y)!=('E_WHD_kWh','Y1')]
    result={}; fields=['metric','year',*months,'Annual']
    with (record.HERE/'table3-rows.tsv').open(newline='') as stream:
        rows=csv.DictReader(stream,delimiter='\t');
        if rows.fieldnames!=fields: raise ValueError('Table3row header')
        order=[]
        for row in rows:
            key=row['metric'],row['year']; order.append(key)
            if key in result or set(row)!=set(fields): raise ValueError('Table3row coverage')
            tokens={m:row[m] for m in fields[2:]}
            if not all(NUMBER.fullmatch(t) and (Q(t)*10).denominator==1 for t in tokens.values()): raise ValueError('Table3decimal representation')
            result[key]=tokens
    if order!=expected: raise ValueError('complete11Table3rows')
    table6={}
    with (record.PARENT/'table6-pmc.tsv').open(newline='') as stream:
        rows=csv.DictReader(stream,delimiter='\t')
        if rows.fieldnames!=['metric','year',*months]: raise ValueError('Table6row header')
        for row in rows:
            key=row['metric'],row['year']
            if key in table6: raise ValueError('duplicate Table6row')
            tokens={m:row[m] for m in months}
            if not all(NUMBER.fullmatch(t) for t in tokens.values()): raise ValueError('Table6numeric token')
            table6[key]=tokens
    if len(table6)!=14 or sum(len(v) for v in result.values())!=143 or sum(len(v) for v in table6.values())!=168: raise ValueError('complete source cell count')
    return result,table6
def box(value,h=Q(1,20)): return [max(Q(0),value-h),value+h]
def residual(a,b): return [a[0]-b[1],a[1]-b[0]]
def disposition(interval): return 'BOXES_OVERLAP' if interval[0]<=0<=interval[1] else 'BOXES_DISJOINT'
def calendar_card(y,month,review):
    num=list(calendar.month_abbr).index(month); year=(2013 if num>=7 else 2014) if y=='Y1' else (2016 if num==1 else 2015)
    D=calendar.monthrange(year,num)[1]; gaps=review['reported_gap_dates'].get(y+':'+month,[])
    if len(gaps)!=len(set(gaps)) or any(date.fromisoformat(g).year!=year or date.fromisoformat(g).month!=num for g in gaps): raise ValueError('gap calendar identity')
    if len(gaps)>=D: raise ValueError('nonpositive observed-day denominator')
    return {'year':y,'month':month,'calendar_year':year,'calendar_month':num,'full_month_days':D,
        'reported_missing_dates':gaps,'reported_gap_day_count':len(gaps),'modeled_proration_factor':Q(D,D-len(gaps))}
def contrast(a,b):
    if a['box_kWh'][0]<=0: raise ValueError('positive Y1box required')
    return {'nominal_decrease_kWh':a['nominal_kWh']-b['nominal_kWh'],'decrease_box_kWh':residual(a['box_kWh'],b['box_kWh']),
        'nominal_relative_decrease':1-b['nominal_kWh']/a['nominal_kWh'],
        'relative_decrease_box':[1-b['box_kWh'][1]/a['box_kWh'][0],1-b['box_kWh'][0]/a['box_kWh'][1]]}
def execute(pin,p):
    table3,table6=source(p); review=record.load(record.HERE/'source-review.json'); h=Q(p['representation_half_width_kWh'])
    calendars=[calendar_card(y,m,review) for y in p['years'] for m in p['months']]; dates={(c['year'],c['month']):c for c in calendars}
    comparisons=[]
    for metric in p['matched_metrics']:
        for y in p['years']:
            for month in p['months']:
                a,b=Q(table3[metric,y][month]),Q(table6[metric,y][month]); c=dates[y,month]; factor=c['modeled_proration_factor']
                ab,bb=box(a,h),[v*factor for v in box(b,h)]; delta=residual(ab,bb)
                comparisons.append({'metric':metric,'year':y,'month':month,'gap_class':'REPORTED_GAP_HYPOTHESIS' if c['reported_gap_day_count'] else 'NO_REPORTED_GAP',
                    'table3_token':table3[metric,y][month],'table6_token':table6[metric,y][month],'raw_residual_kWh':a-b,
                    'modeled_proration_factor':factor,'modeled_table6_kWh':b*factor,'table3_box_kWh':ab,'modeled_table6_box_kWh':bb,
                    'modeled_residual_kWh':a-b*factor,'residual_box_kWh':delta,'status':disposition(delta)})
    annual=[]
    for (metric,y),values in table3.items():
        q=[Q(values[m]) for m in p['months']]; total=sum(q); printed=Q(values['Annual']); sums=[sum(box(v,h)[k] for v in q) for k in [0,1]]
        delta=residual(box(printed,h),sums)
        annual.append({'metric':metric,'year':y,'sum_months_kWh':total,'printed_annual_kWh':printed,'printed_minus_sum_kWh':printed-total,
            'sum_month_boxes_kWh':sums,'printed_annual_box_kWh':box(printed,h),'residual_box_kWh':delta,'status':disposition(delta)})
    boundaries=[]
    for basis in p['aggregation_bases']:
        for spec in p['boundaries']:
            for y in p['years']:
                components=[]
                for metric in spec['metrics']:
                    if metric=='E_WHD_kWh' and y=='Y1':
                        components.append({'metric':metric,'status':'STRUCTURAL_NOT_USED_BY_SOURCE','nominal_kWh':Q(0),'box_kWh':[Q(0),Q(0)]}); continue
                    tokens=table3[metric,y]; values=[Q(tokens[m]) for m in p['months']] if basis=='SUM_REPORTED_MONTHS' else [Q(tokens['Annual'])]
                    components.append({'metric':metric,'status':'REPORTED_COMPONENT','nominal_kWh':sum(values),'box_kWh':[sum(box(v,h)[k] for v in values) for k in [0,1]]})
                boundaries.append({'boundary_id':spec['id'],'aggregation_basis':basis,'year':y,'components':components,
                    'nominal_kWh':sum(c['nominal_kWh'] for c in components),'box_kWh':[sum(c['box_kWh'][k] for c in components) for k in [0,1]],
                    'complete_HVAC_boundary':False,'COP_computed':False})
    contrasts=[]
    for basis in p['aggregation_bases']:
        for spec in p['boundaries']:
            a,b=[next(v for v in boundaries if v['aggregation_basis']==basis and v['boundary_id']==spec['id'] and v['year']==y) for y in p['years']]
            contrasts.append({'boundary_id':spec['id'],'aggregation_basis':basis,**contrast(a,b),'causal_savings':False})
    counts={'new_table3_numeric_cells':143,'parent_table6_numeric_cells_reopened':168,'selected_unique_numeric_cells':311,'structural_NA_fields':13,
        'facility_calendar_month_records':24,'reported_gap_months':sum(c['reported_gap_day_count']>0 for c in calendars),'matched_comparisons':len(comparisons),
        'comparison_statuses':dict(Counter(c['status'] for c in comparisons)),'non_gap_statuses':dict(Counter(c['status'] for c in comparisons if c['gap_class']=='NO_REPORTED_GAP')),
        'gap_month_statuses':dict(Counter(c['status'] for c in comparisons if c['gap_class']=='REPORTED_GAP_HYPOTHESIS')),
        'annual_checks':len(annual),'annual_statuses':dict(Counter(c['status'] for c in annual)),'boundary_cards':len(boundaries),'period_contrasts':len(contrasts)}
    if (len(comparisons),len(annual),len(boundaries),len(contrasts))!=(96,11,12,6): raise ValueError('complete matrix dimensions')
    return {'version':record.VERSION,'status':'PASS','freeze_sha256':pin,'parent_study_sha256':record.PINS['results/study.json'],'parent_audit_sha256':record.PINS['results/audit.json'],
        'source_review_sha256':record.sha(record.HERE/'source-review.json'),'source_assessors':1,'counts':counts,'calendar_cards':calendars,
        'actual_chronology_by_year':{y:[c['month'] for c in sorted((c for c in calendars if c['year']==y),key=lambda c:(c['calendar_year'],c['calendar_month']))] for y in p['years']},
        'comparisons':comparisons,'annual_checks':annual,'boundary_cards':boundaries,'period_contrasts':contrasts,'unit_roles':p['unit_roles'],'limits':p['limits'],
        'new_measurements':0,'new_facilities':0,'original_publisher_body_bytes_preserved':False,'hourly_data_acquired':False,'visual_source_review_performed':False,
        'independent_human_source_review':'PENDING','rights_redistribution_review':'PENDING','measurement_uncertainty_identified':False,
        'physical_validation':False,'native_model_calibration':False,'causal_cross_year_savings':False,'operating_authority':'none'}
