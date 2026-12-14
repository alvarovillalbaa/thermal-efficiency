"""Actual certificate-audit refusals and derived FND evidence records."""
import argparse
import copy
from datetime import datetime,timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
from analyze_heat_disturbance import OWNER,STAGE,OUT,FREEZE,STUDY,AUDIT

sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import audit as domain
import record
import source


def emit(name,obj,check):
    path=OUT/('heat-disturbance-'+name+'.json')
    if check:
        assert path.read_bytes()==record.encoded(obj)
    else:
        record.write(path,obj)


def negative(check=False):
    assert record.sha(STAGE/'results/study.json')==STUDY and record.sha(STAGE/'results/audit.json')==AUDIT
    original=record.load(STAGE/'results/study.json')
    prepared=domain.prepare(FREEZE)
    assert record.pack(domain.verify(original,FREEZE,STUDY,prepared))==record.load(STAGE/'results/audit.json')
    i=next(i for i,c in enumerate(original['cases'])if c['radius_interval_kw']is not None)
    empty=next(i for i,c in enumerate(original['cases'])if c['radius_interval_kw']is None)
    changes=[
        ('physical-error-bound',lambda d:d.update(physical_error_bound_identified=True)),
        ('disturbance-required-periodic',lambda d:d.update(disturbance_required_to_repeat=True)),
        ('arbitrary-input-omitted',lambda d:d.update(arbitrary_measurable_bounded_net_heat_covered=False)),
        ('retuned-command',lambda d:d.update(commands_or_plant_retuned=True)),
        ('feedback',lambda d:d.update(feedback_controller_added=True)),
        ('electricity-saving',lambda d:d.update(electricity_or_savings_evaluated=True)),
        ('old-outcomes',lambda d:d.update(old_outcomes_reclassified=True)),
        ('native-admission',lambda d:d.update(native_or_consumer_admission=True)),
        ('physical-validation',lambda d:d.update(physical_validation=True)),
        ('measurement',lambda d:d.update(new_measurements=1)),
        ('authority',lambda d:d.update(operating_authority='plant')),
        ('radius-unit',lambda d:d['unit_roles'].update(radius='kWh')),
        ('parent-pin',lambda d:d['parent_pins']['repeated-horizon-v1'].__setitem__('results/study.json','0'*64)),
        ('empty-radius-promoted',lambda d:d['cases'][empty].update(zero_disturbance_admitted=True)),
        ('radius-lower',lambda d:d['cases'][i]['radius_interval_kw'].__setitem__(0,'1000')),
        ('radius-upper',lambda d:d['cases'][i]['radius_interval_kw'].__setitem__(1,'0')),
        ('support-threshold',lambda d:d['cases'][i]['upper_support'].__setitem__('threshold_interval_kw',['0','0'])),
        ('incomplete-time-cover',lambda d:d['cases'][i]['cover_trees'].__setitem__(0,'10')),
        ('leaf-count',lambda d:d['cases'][i].update(cover_leaves=0)),
        ('support-query-count',lambda d:d['cases'][i].update(point_support_queries=0)),
        ('upper-boundary-excluded',lambda d:d['cases'][i].update(excluded_probe_kw=d['cases'][i]['radius_interval_kw'][1])),
        ('probe-margin',lambda d:d['cases'][i]['excluded_probe_witness'].update(periodic_margin_lower_K='1000')),
        ('disturbance-sign',lambda d:d['cases'][i]['excluded_probe_witness'].update(constant_disturbance_kw='0')),
        ('source-case-ID',lambda d:d['cases'][i].update(source_case_id='invented')),
        ('case-omitted',lambda d:d['cases'].pop()),
        ('budget-omitted',lambda d:d['budgets'].pop()),
        ('budget-status',lambda d:d['budgets'][0].update(status='invented')),
        ('joint-dwell',lambda d:d['budgets'][0].update(joint_thermal_and_dwell_certified=False)),
        ('count',lambda d:d['counts'].update(source_cases=0))]
    checks=[]
    for name,mutate in changes:
        fake=copy.deepcopy(original)
        mutate(fake)
        assert record.encoded(fake)!=record.encoded(original)
        try:
            domain.verify(fake,FREEZE,STUDY,prepared)
        except ValueError as e:
            checks.append({'case':name,'rejected':True,'scope':'actual_domain_audit_with_reused_verified_source_and_arithmetic_cache',
                'structured_errors':[{'code':'heat_disturbance_domain_rejection','message':str(e)}]})
        else:
            raise AssertionError('corruption admitted:'+name)
    value={'status':'PASS','positive_complete_domain_audit_recomputed':True,'verified_source_and_numeric_cache_reused':True,
        'whole_record_refusals':len(checks),'checks':checks,'checker_sha256':record.sha(Path(__file__)),
        'study_sha256':STUDY,'audit_sha256':AUDIT,'exceptions_counted':['ValueError'],'physical_validation':False}
    emit('negative',value,check)
    print({'status':'PASS','whole_record_refusals':len(checks)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    p=record.checked(FREEZE)
    source.accepted()
    path=OUT/'heat-disturbance-fnd.json'
    created=record.load(path)['created_at']if check else datetime.now(timezone.utc).isoformat()
    parent=record.load(OWNER/'docs/results/2026/11-21/repeated-horizon-study.artifact.json')['artifact_id']
    refs=['urn:sha256:'+source.PINS[n]['results/study.json']for n in source.PINS]+['urn:sha256:'+record.sha(STAGE/'source-binding.json')]
    specs=[('freeze',STAGE/'freeze.json'),('study',STAGE/'results/study.json'),('audit',STAGE/'results/audit.json'),
        ('analysis',OUT/'heat-disturbance-analysis.json'),('cases',OUT/'heat-disturbance-cases.csv'),('budgets',OUT/'heat-disturbance-budgets.csv'),
        ('covers',OUT/'heat-disturbance-covers.csv'),('source-binding',STAGE/'source-binding.json')]
    def errors(obj):
        found=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        for k,v in [('units',p['unit_roles']),('producer_version','sha256:'+FREEZE),('evidence_class','derived')]:
            if obj[k]!=v:
                found.append({'code':'heat_disturbance_'+k,'path':k})
        if obj['provenance']['source_refs']!=refs or obj['provenance']['parent_artifact_ids']!=[parent]:
            found.append({'code':'heat_disturbance_source_graph','path':'provenance'})
        return found
    artifacts,checks,graph=[],[],[]
    for name,payload in specs:
        obj={'schema_version':'0.1.0','artifact_id':'EN-04:heat-disturbance:1.0.0:'+name,'project_id':'EN-04',
            'artifact_type':'AuthoredAllFutureNetHeatRadiusEvidence','producer_version':'sha256:'+FREEZE,
            'payload_schema':'en04/heat-disturbance/'+name+'/1.0.0','payload_path':str(payload.relative_to(OWNER)),
            'payload_sha256':record.sha(payload),'units':p['unit_roles'],'evidence_class':'derived',
            'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':refs,'parent_artifact_ids':[parent]},'limitations':p['limits']}
        assert not errors(obj),errors(obj)
        target=OUT/('heat-disturbance-'+name+'.artifact.json')
        if check:
            assert target.read_bytes()==record.encoded(obj)
        else:
            record.write(target,obj)
        artifacts.append({'path':target.name,'sha256':record.sha(target)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':
                fake['payload_sha256']='0'*64
            elif kind=='producer':
                fake['producer_version']='main'
            else:
                fake['units']['net_heat_disturbance']='kWh'
            found=errors(fake)
            assert found
            checks.append({'artifact':name,'tamper':kind,'rejected':True,'structured_errors':found})
        if name=='study':
            for kind in ['source','parent','evidence-class']:
                fake=copy.deepcopy(obj)
                if kind=='source':
                    fake['provenance']['source_refs'][0]='urn:sha256:'+'0'*64
                elif kind=='parent':
                    fake['provenance']['parent_artifact_ids']=[]
                else:
                    fake['evidence_class']='empirical'
                found=errors(fake)
                assert found
                graph.append({'tamper':kind,'rejected':True,'structured_errors':found})
    value={'status':'PASS','created_at':created,'artifacts':artifacts,'structured_tamper_refusals':len(checks),'checks':checks,
        'source_graph_refusals':graph,'source_bindings_reopened':len(record.load(STAGE/'source-binding.json')['owner_files']),
        'FND_source_changed':False,'new_measurements':0,'native_or_consumer_admission':False,'physical_validation':False}
    emit('fnd',value,check)
    print({'status':'PASS','artifacts':len(artifacts),'structured_tamper_refusals':len(checks),'source_graph_refusals':len(graph)})


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('mode',choices=['negative','contracts'])
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    globals()[args.mode](args.check)
