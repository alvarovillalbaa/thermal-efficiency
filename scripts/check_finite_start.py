"""Whole-report corruption controls and FND unit/payload contracts."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/finite-start-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'));import record;import audit
FREEZE='67ddf611b1e74d889913e94808fed6dffd3505503cfd59acae6254afc33bde79'


def negative(check=False):
    original=record.load(STAGE/'results/study.json');audit.verify(original,FREEZE)
    good=next(i for i,r in enumerate(original['cases']) if r['status']=='CERTIFIED_ALL_PHASES');bad=next(i for i,r in enumerate(original['cases']) if r['status']=='VIOLATION_WITNESS')
    mutations=[('missing-case',lambda d:d['cases'].pop()),('duplicate-case',lambda d:d['cases'].__setitem__(1,copy.deepcopy(d['cases'][0]))),
        ('summary-loss',lambda d:d['summaries'].pop()),('case-count',lambda d:d['counts'].update(cases=323)),
        ('initial-temperature',lambda d:d['cases'][0].update(initial_temperature_c=['0','0'])),
        ('period',lambda d:d['cases'][0].update(period_h='1')),('duty',lambda d:d['cases'][0].update(duty='1/2')),
        ('incomplete-cover',lambda d:d['cases'][good]['cover_trees'].__setitem__(0,'1')),
        ('narrow-global-envelope',lambda d:d['cases'][good].update(certified_all_time_temperature_range_c=['20','20'])),
        ('witness-point',lambda d:d['cases'][bad]['witness'].update(time_h='0')),
        ('infinite-time-promotion',lambda d:d.update(infinite_horizon_certified=True)),('electricity-promotion',lambda d:d.update(electricity_or_savings_evaluated=True))]
    checks=[]
    for label,change in mutations:
        fake=copy.deepcopy(original);change(fake)
        try:audit.verify(fake,FREEZE)
        except (AssertionError,ValueError,KeyError) as e:checks.append({'case':label,'rejected':True,'exception_type':type(e).__name__})
        else:raise AssertionError('corruption accepted:'+label)
    result={'status':'PASS','complete_report_corruptions_refused':len(checks),'checks':checks,'checker_sha256':record.sha(Path(__file__)),'study_sha256':record.sha(STAGE/'results/study.json')}
    path=OUT/'finite-start-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','complete_report_corruptions_refused':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);receipt=OUT/'finite-start-fnd.json';created=record.load(receipt)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    parent=record.load(OUT/'weather-phase-study.artifact.json')['artifact_id'];prefix='successors/finite-start-v1/'
    units={'time':'h','temperature':'degC','temperature_difference':'K','heat_rate':'kW','heat_capacity':'kWh/K','conductance':'kW/K','duty':'1'}
    artifacts=[];checks=[]
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=units:found+=[{'code':'finite_start_unit_contract','path':'units'}]
        return found
    for label,payload in [('freeze',prefix+'freeze.json'),('source-binding',prefix+'source-binding.json'),('study',prefix+'results/study.json'),
        ('audit',prefix+'results/audit.json'),('analysis','docs/results/2026/11-19/finite-start-analysis.json')]:
        obj={'schema_version':'0.1.0','artifact_id':'EN-04:finite-start:1.0.0:'+label,'project_id':'EN-04','artifact_type':'FiniteInitialComfortEvidence',
            'producer_version':'sha256:'+FREEZE,'payload_schema':'en04/finite-start/'+label+'/1.0.0','payload_path':payload,'payload_sha256':record.sha(OWNER/payload),
            'units':units,'evidence_class':'derived','provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,
                'source_refs':['successors/weather-phase-v1/reference.md','successors/compressor-cycle-v1/inputs.json'],'parent_artifact_ids':[parent]},
            'limitations':['Authored RC/weather/initial-state stress sets. No measured equipment,warm-up,uncertainty distribution or independent physical replicate.',
                'Continuous first48h at inherited fixed Lmin,full heating on at zero. Failed universal certificate means some fixed phase/initial endpoint fails,not every phase.',
                'No infinite-time claim,period-family exclusion,irregular feedback,matched terminal heat inventory,electrical savings or EN05/EN03 admission.',
                'Independent rational arithmetic shares written ODE/norm argument;not a formal proof assistant,physical confidence interval or operating authority.']}
        assert not errors(obj),errors(obj);path=OUT/('finite-start-'+label+'.artifact.json')
        if check:assert path.read_bytes()==record.encoded(obj)
        else:record.write(path,obj)
        artifacts.append({'path':path.name,'sha256':record.sha(path)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['temperature_difference']='degC'
            found=errors(fake);assert found;checks.append({'id':label,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'structured_tamper_refusals':len(checks),'checks':checks,
        'new_observation_dataset_claimed':False,'FND_source_changed':False,'independent_physical_validation':False}
    if check:assert receipt.read_bytes()==record.encoded(result)
    else:record.write(receipt,result)
    print({'status':'PASS','artifacts':len(artifacts),'structured_tamper_refusals':len(checks)})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['negative','contracts']);p.add_argument('--check',action='store_true');a=p.parse_args();globals()[a.mode](a.check)
