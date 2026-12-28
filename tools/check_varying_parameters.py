"""Verify EN04 dynamic parameter evidence and its interchange records."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/varying-parameters-v1'
OUT = OWNER/'docs/results/2026/11-24'
PREFIX = 'varying-parameters-'
FREEZE = '4f0b00ab274a9058e341885325dc88c04aef24dbb8237de47e9b668f1286c34b'
sys.path[:0] = [str(STAGE),str(OWNER.parent/'research-contracts/src')]
import audit
import record
from research_contracts import validate, verify_payloads


def refused(value,pin,protocol):
    def bad_rate(x):
        x['roles'][0].update(capacitance_excess_decay_rate_per_h='1')

    def promote_failure(x):
        row = next(r for r in x['roles'] if r['status'] == record.REFUTED)
        row['status'] = record.CERTIFIED

    cases = [('missing_role',lambda x:x['roles'].pop()),('modified_time_law',bad_rate),
             ('retag_failed_member',promote_failure),('invented_cold_boundary',lambda x:x.update(largest_outdoor_upper_c='0')),
             ('changed_heat_tape',lambda x:x.update(source_tape_set_sha256='0'*64)),
             ('claimed_arbitrary_capacity',lambda x:x.update(capacitance_class='Any measurable capacity')),
             ('removed_smoothing_error',lambda x:x['control'].update(smoothing_error_upper_K='0')),
             ('physical_promotion',lambda x:x.update(physical_validation=True))]
    result = []
    for label,modify in cases:
        altered = deepcopy(value)
        modify(altered)
        try:
            audit.evaluate(altered,FREEZE,pin,protocol)
        except ValueError as exc:
            result.append({'case':label,'reason':str(exc),'rejected':True})
        else:
            raise AssertionError(label)
    return result


def artifacts(protocol,created):
    parent = record.load(OUT/'corner-comfort-study.artifact.json')
    assert parent['payload_sha256'] == record.PINS['results/study.json']
    assert not validate(parent,'artifact',root=OWNER) and not verify_payloads(parent,root=OWNER)
    revision = 'sha256:'+FREEZE
    lineage = {'created_at':created,'producer_revision':revision,'parent_artifact_ids':[parent['artifact_id']],
               'source_refs':['urn:sha256:'+v for v in record.PINS.values()]}

    def errors(obj):
        found = validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        for k,expected in [('units',protocol['units']),('producer_version',revision),('provenance',lineage),
                           ('evidence_class','derived')]:
            if obj[k] != expected:
                found.append({'code':'varying_parameters_'+k,'path':k})
        return found

    entries,rejections = {},[]
    for role,relative in [('freeze','freeze.json'),('study','results/study.json'),('audit','results/audit.json')]:
        path = STAGE/relative
        obj = {'schema_version':'0.1.0','artifact_id':f'EN-04:varying-parameters:1.0.0:{role}',
               'project_id':'EN-04','artifact_type':'VariableParameterComfortTransfer','producer_version':revision,
               'payload_schema':f'en04/varying-parameters/{role}/1.0.0','payload_path':str(path.relative_to(OWNER)),
               'payload_sha256':record.sha(path),'units':protocol['units'],'evidence_class':'derived',
               'provenance':lineage,'limitations':protocol['limits']}
        assert not errors(obj)
        entries[PREFIX+role+'.artifact.json'] = obj
        for label,changes in [('hash',{'payload_sha256':'0'*64}),('producer',{'producer_version':'main'}),
                              ('units',{'units':{**protocol['units'],'decay_rate':'1/s'}}),
                              ('source',{'provenance':{**lineage,'source_refs':lineage['source_refs'][:-1]}})]:
            found = errors({**obj,**changes})
            assert found, (role,label)
            rejections.append({'artifact':role,'case':label,'rejected':True,'structured_errors':found})
    return entries,rejections


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    a = cli.parse_args()
    protocol = record.checked(FREEZE)
    path = STAGE/'results/study.json'
    pin = record.sha(path)
    value = record.load(path)
    proof = audit.evaluate(value,FREEZE,pin,protocol)
    audit_path = STAGE/'results/audit.json'
    assert audit_path.read_bytes() == record.encoded(proof)
    summary = {'status':'PASS','study_sha256':pin,'counts':value['counts'],
               'largest_outdoor_upper_c':value['largest_outdoor_upper_c'],
               'certified_capacitance_decay_time_h':value['certified_capacitance_decay_time_h'],
               'control':value['control'],'physical_validation':False}
    receipt = PREFIX+'portable.json'
    date = record.load(OUT/receipt)['created_at'] if a.check else datetime.now(timezone.utc).isoformat()
    entries,rejections = artifacts(protocol,date)
    entries[receipt] = {'status':'PASS','created_at':date,'study_sha256':pin,'audit_sha256':record.sha(audit_path),
                        'analysis_sha256':record.digest(summary),'checks':rejections,
                        'artifact_sha256':{k:record.digest(v) for k,v in entries.items()},
                        'report_checks':refused(value,pin,protocol),'physical_validation':False}
    entries[PREFIX+'analysis.json'] = summary
    if not a.check:
        assert all(not (OUT/name).exists() for name in entries)
    for name,obj in entries.items():
        if a.check:
            assert (OUT/name).read_bytes() == record.encoded(obj),name
        else:
            record.write(OUT/name,obj)
    print('PASS: three FND-01 envelopes, twelve artifact and eight report refusals')


if __name__ == '__main__':
    main()
