"""Complete comparison/source-prefix corruptions and conditional FND01 artifacts."""
import argparse
import copy
from datetime import datetime,timezone
from pathlib import Path
import sys
import tempfile
OWNER=Path(__file__).resolve().parents[1];BASE=OWNER/'successors/nist-minute-parity-v1';STAGE=BASE/'reader-v1.0.2';OUT=OWNER/'docs/results/2026/11-21'
sys.path.insert(0,str(STAGE));sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
import audit
import record
from analyze_nist_minute_parity import FREEZE,STUDY,AUDIT


def negative(check=False):
    d=record.load(STAGE/'results/study.json');assert audit.verify(d,FREEZE,STUDY)==record.load(STAGE/'results/audit.json')
    cases=[('missing-role',lambda x:x['roles'].pop()),('missing-window',lambda x:x['windows'].pop()),('missing-group',lambda x:x['groups'].pop()),
        ('missing-unit-card',lambda x:x['metadata_pairs'].pop()),('erase-auxiliary-lexeme',lambda x:x['prefixes']['Y1']['auxiliary_lexemes'].pop()),
        ('round-source-seconds',lambda x:x['prefixes']['Y1'].update(first_utc_second=x['prefixes']['Y1']['first_utc_second']//60*60)),
        ('erase-missing-hour',lambda x:next(r for r in x['roles'] if r['status']=='HOURLY_MISSING').update(hourly_lexeme='0',status='COMPATIBLE_UNDER_HYPOTHESIS')),
        ('false-mean',lambda x:next(r for r in x['roles'] if r['minute_mean'] is not None).update(minute_mean='0')),
        ('encoding-bound-inflation',lambda x:next(r for r in x['roles'] if r['status']=='INCOMPATIBLE_UNDER_HYPOTHESIS').update(numerical_envelope='1000000',status='COMPATIBLE_UNDER_HYPOTHESIS')),
        ('unavailable-window-as-covered',lambda x:next(w for w in x['windows'] if not w['available']).update(available=True,present_minute_ticks=60,absent_expected_minute_ticks=0)),
        ('prefix-as-complete-object',lambda x:x['prefixes']['Y2'].update(whole_minute_object=True,full_object_digest_verified=True)),
        ('physical-unit-promotion',lambda x:x['limits'].update(physical_unit_identified=True)),('HOLD-erasure',lambda x:x.update(empirical_identification_admission='ADMITTED')),
        ('downstream-admission',lambda x:x['limits'].update(native_or_downstream_admission=True)),('signed-history-promotion',lambda x:x['lineage'].update(signed_author_provenance=True)),
        ('historical-body-resolution-promotion',lambda x:x['lineage'].update(historical_S3_body_correspondence_resolved=True))]
    checks=[]
    for name,mutate in cases:
        fake=copy.deepcopy(d);mutate(fake);assert fake!=d
        try:audit.verify(fake,FREEZE,STUDY)
        except (ValueError,AssertionError,KeyError,TypeError,IndexError,ArithmeticError) as e:checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'minute_parity_refused','message':str(e)}]})
        else:raise AssertionError('report corruption admitted:'+name)
    raw=(BASE/'source/direct/minute-y1.prefix.csv').read_bytes();rows=raw.split(b'\n');first=rows[1]
    changes=[('unknown-auxiliary',raw.replace(b'DayOfWeek',b'OtherColumn',1)),('duplicate-time',b'\n'.join([rows[0],first,first,*rows[2:]])),
        ('wrong-record-width',b'\n'.join([rows[0],first+b',1',*rows[2:]])),('nonfinite-numeric',b'\n'.join([rows[0],b','.join(first.split(b',')[:3]+[b'NaN']+first.split(b',')[4:]),*rows[2:]]))]
    source=record.load(BASE/'protocol.json')['sources'][0]
    with tempfile.TemporaryDirectory(prefix='nist-prefix-negative-') as folder:
        for i,(name,fake) in enumerate(changes):
            path=Path(folder)/(str(i)+'.csv');path.write_bytes(fake)
            try:audit.prefix(path,source,['','NA'])
            except (ValueError,AssertionError,KeyError,TypeError,IndexError,ArithmeticError) as e:checks.append({'case':name,'rejected':True,'structured_errors':[{'code':'minute_prefix_refused','message':str(e)}]})
            else:raise AssertionError('prefix corruption admitted:'+name)
    result={'status':'PASS','whole_report_refusals':len(cases),'prefix_refusals':len(changes),'checks':checks,'checker_sha256':record.sha(Path(__file__)),'study_sha256':STUDY,'audit_sha256':AUDIT}
    path=OUT/'nist-minute-parity-negative.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','whole_report_refusals':len(cases),'prefix_refusals':len(changes)})


def contracts(check=False):
    from research_contracts import validate,verify_payloads
    record.checked(FREEZE);receipt=OUT/'nist-minute-parity-fnd.json';created=record.load(receipt)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    prefix='successors/nist-minute-parity-v1/';active=prefix+'reader-v1.0.2/';specs=[('registration',prefix+'protocol.json'),('reader-freeze',active+'freeze.json'),
        ('source-manifest',prefix+'source/manifest.json'),('Git-lineage',prefix+'source/git-lineage.json'),('study',active+'results/study.json'),('audit',active+'results/audit.json'),
        ('analysis','docs/results/2026/11-21/nist-minute-parity-analysis.json')]
    units={'UTC_time':'s','declared_C_temperature':'degC','declared_F_temperature':'degF','electrical_power':'W','airflow':'ft3/min','counts':'1'}
    def errors(obj):
        e=validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        if obj['units']!=units:e+=[{'code':'minute_parity_units','path':'units'}]
        return e
    artifacts=[];checks=[]
    for label,payload in specs:
        obj={'schema_version':'0.1.0','artifact_id':'EN-04:nist-minute-parity:1.0.2:'+label,'project_id':'EN-04','artifact_type':'ConditionalPartialSourceAggregationAudit',
            'producer_version':'sha256:'+FREEZE,'payload_schema':'en04/nist-minute-parity/'+label+'/1.0.2','payload_path':payload,'payload_sha256':record.sha(OWNER/payload),'units':dict(units),'evidence_class':'derived',
            'provenance':{'created_at':created,'producer_revision':'sha256:'+FREEZE,'source_refs':['urn:sha256:'+FREEZE],'parent_artifact_ids':[]},
            'limitations':['Two exact65536byte minute prefixes and two minute metadata bodies,257301new response bytes. Ranges do not acquire full minute objects or verify their digests. Git blob/index relationships are byte/version evidence,not signed author authentication or missing historical S3body equivalence.',
                'First3hourly rows per year,60channel slots and720repeated hypothesis roles. All time-label/temperature-map/numerical alternatives retained.48nonmissing start-label identity slots are numerically compatible,not independent physical confirmation or annual source validation.',
                'Literal nonzero seconds,cadence changes and both auxiliary columns are retained. Occupied clock-minute bins are not authenticated acquisition instants,validity flags or physical sensor-clock coverage. Missing values are never zero.',
                'Units above reproduce source declarations only;temperature maps are alternative coordinate hypotheses,not an adopted repair or physical unit identification. Binary64/encoding envelopes are computational assumptions,not calibrated metrology.',
                'Two failed frozen readers and four subprocess DNS failures remain. Reader1.0.2 changes schema/clock admission only;registered targets,maps,numerical tolerances and missing policy remain. Source IO,exact rational arithmetic and registered hypotheses are shared.',
                'Empirical identification stays HOLD. No heat-output numerator,COP,energy saving,thermal parameter fit,native/downstream admission,hardware or operating authority. Earlier175210hourly slots,invalid readings,source/table discrepancies and failed models remain unchanged.']}
        assert not errors(obj),errors(obj);path=OUT/('nist-minute-parity-'+label+'.artifact.json')
        if check:assert path.read_bytes()==record.encoded(obj)
        else:record.write(path,obj)
        artifacts.append({'path':path.name,'sha256':record.sha(path)})
        for kind in ['hash','producer','units']:
            fake=copy.deepcopy(obj)
            if kind=='hash':fake['payload_sha256']='0'*64
            elif kind=='producer':fake['producer_version']='main'
            else:fake['units']['UTC_time']='h'
            found=errors(fake);assert found;checks.append({'artifact':label,'tamper':kind,'rejected':True,'structured_errors':found})
    result={'status':'PASS','created_at':created,'artifacts':artifacts,'tamper_refusals':len(checks),'checks':checks,'new_complete_dataset_issued':False,'physical_validation':False,'empirical_identification_admission':'HOLD','FND_source_changed':False}
    if check:assert receipt.read_bytes()==record.encoded(result)
    else:record.write(receipt,result)
    print({'status':'PASS','artifacts':len(artifacts),'tamper_refusals':len(checks),'admission':'HOLD'})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['negative','contracts']);p.add_argument('--check',action='store_true');a=p.parse_args();globals()[a.mode](a.check)
