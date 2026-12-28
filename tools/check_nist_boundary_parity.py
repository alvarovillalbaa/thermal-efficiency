"""Real full-report corruptions and portable derived-artifact unit contracts."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys
import analyze_nist_boundary_parity as presentation
record,audit=presentation.record,presentation.audit
OWNER,STAGE,OUT=presentation.OWNER,presentation.STAGE,presentation.OUT
FREEZE,STUDY=presentation.FREEZE,presentation.STUDY
def negative(check=False):
    original=record.load(STAGE/'results/study.json'); audit.verify(original,FREEZE,STUDY)
    bad=next(i for i,r in enumerate(original['comparisons']) if r['status']=='BOXES_DISJOINT')
    gap=next(i for i,r in enumerate(original['comparisons']) if r['modeled_proration_factor']!='1')
    structural=next((i,j) for i,r in enumerate(original['boundary_cards']) for j,c in enumerate(r['components']) if c['status']=='STRUCTURAL_NOT_USED_BY_SOURCE')
    annual=next(i for i,r in enumerate(original['annual_checks']) if r['printed_minus_sum_kWh']!='0')
    i,j=structural
    changes=[('missing-comparison',lambda d:d['comparisons'].pop()),
        ('erased-disjoint-finding',lambda d:d['comparisons'][bad].update(status='BOXES_OVERLAP')),
        ('omitted-proration',lambda d:d['comparisons'][gap].update(modeled_proration_factor='1')),
        ('rewritten-source-token',lambda d:d['comparisons'][bad].update(table3_token='832.1')),
        ('annual-sum-forced-equal',lambda d:d['annual_checks'][annual].update(printed_minus_sum_kWh='0')),
        ('structural-absence-as-measurement',lambda d:d['boundary_cards'][i]['components'][j].update(status='REPORTED_COMPONENT')),
        ('double-counted-resistance',lambda d:d['boundary_cards'][0]['components'].append({'metric':'R_heat_kWh','status':'REPORTED_COMPONENT','nominal_kWh':'1','box_kWh':['1','1']})),
        ('causal-savings-promotion',lambda d:d.update(causal_cross_year_savings=True)),
        ('visual-review-promotion',lambda d:d.update(visual_source_review_performed=True)),
        ('publisher-byte-promotion',lambda d:d.update(original_publisher_body_bytes_preserved=True)),
        ('display-order-as-chronology',lambda d:d['actual_chronology_by_year'].update(Y2=['Jul','Aug','Sep','Oct','Nov','Dec','Jan','Feb','Mar','Apr','May','Jun'])),
        ('wrong-energy-unit',lambda d:d['unit_roles'].update(energy='Wh'))]
    checks=[]
    for label,change in changes:
        fake=copy.deepcopy(original); change(fake)
        if fake==original: raise ValueError('no-op mutation:'+label)
        try: audit.verify(fake,FREEZE,STUDY)
        except ValueError as e: checks.append({'case':label,'rejected':True,'structured_errors':[{'code':'whole_report_mismatch','message':str(e)}]})
        else: raise ValueError('corruption accepted:'+label)
    result={'status':'PASS','positive_baseline_recomputed':True,'complete_report_corruptions_refused':len(checks),'checks':checks,
        'checker_sha256':record.sha(Path(__file__)),'study_sha256':STUDY,'exceptions_counted':['ValueError']}
    path=OUT/'nist-boundary-parity-negative.json'
    if check:
        if path.read_bytes()!=record.encoded(result): raise ValueError('negative readback')
    else: record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})
def contracts(check=False):
    sys.path.insert(0,str(OWNER.parent/'research-contracts/src')); from research_contracts import validate,verify_payloads
    p=record.checked(FREEZE); path=OUT/'nist-boundary-parity-fnd.json'
    created=record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    parent=record.load(OWNER/'docs/results/2026/11-19/nist-hvac-study.artifact.json')['artifact_id']
    units=p['unit_roles']; prefix='successors/nist-boundary-parity-v1/'; artifacts=[]; checks=[]
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=units: found.append({'code':'nist_boundary_unit_contract','path':'units'})
        return found
    for label,payload in [('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),('study',prefix+'results/study.json'),
        ('audit',prefix+'results/audit.json'),('analysis','docs/results/2026/11-20/nist-boundary-parity-analysis.json'),
        ('source-review',prefix+'source-review.json'),('protocol',prefix+'protocol.json')]:
        obj={'schema_version':'0.1.0','artifact_id':'EN-04:nist-boundary-parity:1.0.0:'+label,'project_id':'EN-04',
            'artifact_type':'ReportedEnergyBoundaryAccountingEvidence','producer_version':'sha256:'+FREEZE,
            'payload_schema':'en04/nist-boundary-parity/'+label+'/1.0.0','payload_path':payload,'payload_sha256':record.sha(OWNER/payload),
            'units':dict(units),'evidence_class':'derived','provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,
                'source_refs':[prefix+'source-review.json',prefix+'reference.md','https://doi.org/10.1115/1.4037815'],
                'parent_artifact_ids':[parent]},'limitations':p['limits']}
        found=errors(obj)
        if found: raise ValueError(found)
        target=OUT/('nist-boundary-parity-'+label+'.artifact.json')
        if check:
            if target.read_bytes()!=record.encoded(obj): raise ValueError('FND readback:'+label)
        else: record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash': fake['payload_sha256']='0'*64
            elif kind=='producer': fake['producer_version']='main'
            else: fake['units']['energy']='Wh'
            found=errors(fake)
            if not found: raise ValueError('FND corruption accepted')
            checks.append({'id':label,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'structured_tamper_refusals':len(checks),'checks':checks,
        'new_observation_dataset_issued':False,'rights_grant_claimed':False,'FND_source_changed':False,'physical_validation':False}
    if check:
        if path.read_bytes()!=record.encoded(result): raise ValueError('FND receipt readback')
    else: record.write(path,result)
    print({'status':'PASS','artifacts':len(artifacts),'structured_tamper_refusals':len(checks)})
if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('mode',choices=['negative','contracts']); parser.add_argument('--check',action='store_true'); a=parser.parse_args(); globals()[a.mode](a.check)
