"""Whole-report refusals and FND provenance for normalized literature cells."""
import argparse
import copy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/reported-heatpump-v1'
OUT = OWNER / 'docs/results/2026/11-19'
sys.path.insert(0, str(STAGE)); sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
import record
import audit
from analyze_reported_heatpump import FREEZE, STUDY


def negative(check=False):
    original = record.load(STAGE / 'results/study.json')
    mutations = [
        ('altered-source-cell', lambda d: d['source_cells'][0].update(lexeme='1.0')),
        ('missing-month', lambda d: d['monthly'].pop()),
        ('cross-year-join', lambda d: d['monthly'][0].update(year='Y2')),
        ('zero-input-finite-COP', lambda d: d['monthly'][0].update(ratio='0')),
        ('mean-promoted-as-pooled', lambda d: d['groups'][0].update(pooled_ratio=d['groups'][0]['unweighted_positive_input_ratio'])),
        ('resistance-ignored', lambda d: d['groups'][0].update(R_kWh='0')),
        ('gap-erased', lambda d: d['monthly'][1].update(source_gap_tag=None)),
        ('physical-promotion', lambda d: d['limits'].update(physical_validation=True)),
        ('hourly-data-promotion', lambda d: d['limits'].update(hourly_data_acquired=True)),
        ('independent-review-promotion', lambda d: d['limits'].update(independent_human_source_review='PASS')),
        ('zero-output-input-omitted', lambda d: next(c for c in d['monthly'] if c['id'] == 'Y2:May:heat').update(E_kWh='0')),
        ('symmetric-boundary-promoted', lambda d: d['groups'][0]['resistance_diagnostic'].update(unity_bookkeeping_Q_minus_R_over_E_minus_R=d['groups'][0]['resistance_diagnostic']['asymmetric_Q_over_E_minus_R']))]
    checks = []
    for name, mutate in mutations:
        fake = copy.deepcopy(original); mutate(fake)
        try:
            audit.verify(fake, FREEZE, STUDY)
        except (ValueError, KeyError, TypeError, ZeroDivisionError) as exc:
            checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'reported_accounting_refused', 'message': str(exc)}]})
        else:
            raise AssertionError('complete-report mutation admitted: '+name)
    result = {'status': 'PASS', 'complete_report_corruptions_refused': len(checks), 'checks': checks,
              'checker_sha256': record.sha(Path(__file__)), 'study_sha256': STUDY}
    target = OUT / 'nist-hvac-negative-reports-v2.json'
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print({'status': 'PASS', 'complete_report_corruptions_refused': len(checks)})


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    protocol = record.checked(FREEZE); receipt = OUT / 'nist-hvac-fnd.json'
    initial_artifact = OUT / 'nist-hvac-freeze.artifact.json'
    created = (record.load(receipt)['created_at'] if check else record.load(initial_artifact)['provenance']['created_at']
               if initial_artifact.exists() else datetime.now(timezone.utc).isoformat())
    prefix = 'successors/reported-heatpump-v1/'
    payloads = [('freeze', prefix+'freeze.json'), ('source-binding', prefix+'source-binding.json'), ('study', prefix+'results/study.json'),
                ('audit', prefix+'results/audit.json'), ('analysis', 'docs/results/2026/11-19/nist-hvac-analysis.json'), ('table', prefix+'table6-pmc.tsv')]
    units = {'thermal_energy': 'kWh', 'electrical_energy': 'kWh', 'resistance_electrical_energy': 'kWh', 'energy_ratio': '1'}
    limitations = [protocol['registration'], protocol['rounding'], protocol['resistance'],
        'Normalized transcription of168 selected printed cells,24 facility-month records,one facility,two exposed test periods. One source assessor;independent human review pending. No original publisher-body bytes or hourly data.',
        'Reported subsystem values are not prorated for missing dates. Mode boundary excludes some HVAC/whole-building loads;no complete-year SPF,native model calibration,causal cross-year savings or physical validation. Rights review pending.']
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['units'] != units:
            found += [{'code': 'heatpump_units_mismatch', 'path': 'units'}]
        return found
    artifacts, checks = [], []
    for label, path in payloads:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-04:reported-heatpump:1.0.0:'+label, 'project_id': 'EN-04',
            'artifact_type': 'ReportedHeatPumpAccounting', 'producer_version': 'sha256:'+FREEZE,
            'payload_schema': 'en04/reported-heatpump/'+label+'/1.0.0', 'payload_path': path, 'payload_sha256': record.sha(OWNER / path),
            'units': dict(units), 'evidence_class': 'literature' if label == 'table' else 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                'source_refs': ['https://doi.org/10.1115/1.4037815', 'urn:sha256:'+FREEZE], 'parent_artifact_ids': []}, 'limitations': limitations}
        assert not errors(obj), errors(obj)
        target = OUT / ('nist-hvac-'+label+'.artifact.json')
        if check or target.exists():
            assert target.read_bytes() == record.encoded(obj)
        else:
            record.write(target, obj)
        artifacts.append({'path': target.name, 'sha256': record.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['energy_ratio'] = 'kWh'
            found = errors(fake); assert found
            checks.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    ids = {year: [year+':'+month for month in protocol['months']] for year in protocol['years']}
    dataset = {'schema_version': '0.1.0', 'dataset_id': 'EN-04:reported-heatpump:table6:1.0.0', 'project_id': 'EN-04',
        'payload': {'artifact_id': 'EN-04:reported-heatpump:1.0.0:table', 'locator': prefix+'table6-pmc.tsv',
                    'sha256': record.sha(STAGE / 'table6-pmc.tsv'), 'hash_scope': 'payload'},
        'source_url': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC5865221/',
        'source_version': 'DOI10.1115/1.4037815:Table6:seven-selected-metrics:normalized-single-assessor-transcription-v1',
        'accessed_on': '2026-11-19', 'evidence_class': 'literature',
        'rights': {'status': 'unresolved', 'basis': 'Public primary source read;no independent redistribution-rights determination',
                   'allowed_uses': [], 'redistribution': 'requires_review'},
        'sensitivity': 'public_nonpersonal', 'row_count': 24,
        'splits': [{'name': year, 'record_ids': ids[year]} for year in protocol['years']],
        'split_policy': {'grouping_key': 'facility-test-period-month (seven metric cells per record,not independent specimens)',
            'time_policy': 'Y1July2013-June2014,Y2February2015-January2016;source column orderJuly-June retained without chronology claim',
            'deduplication_policy': '24unique reported month records,168selected cells;second representation is a transcription check,not another dataset',
            'holdout_access_policy': 'All cells exposed before registration;no untouched holdout or independent replication'},
        'parent_dataset_ids': [], 'limitations': limitations}
    def dataset_errors(obj):
        found = validate(obj, 'dataset', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['row_count'] != 24 or obj['splits'] != dataset['splits']:
            found += [{'code': 'reported_month_membership', 'path': 'splits'}]
        if obj['rights']['redistribution'] != 'requires_review' or obj['evidence_class'] != 'literature':
            found += [{'code': 'unsupported_source_authority', 'path': 'rights'}]
        return found
    assert not dataset_errors(dataset), dataset_errors(dataset)
    target = OUT / 'nist-hvac-dataset.json'
    if check:
        assert target.read_bytes() == record.encoded(dataset)
    else:
        record.write(target, dataset)
    for kind in ['hash', 'row_count', 'split', 'rights']:
        fake = copy.deepcopy(dataset)
        if kind == 'hash':
            fake['payload']['sha256'] = '0'*64
        elif kind == 'row_count':
            fake['row_count'] = 168
        elif kind == 'split':
            fake['splits'][0]['record_ids'].pop()
        else:
            fake['rights']['redistribution'] = 'allowed'
        found = dataset_errors(fake); assert found
        checks.append({'artifact': 'dataset', 'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts,
              'dataset': {'path': target.name, 'sha256': record.sha(target)}, 'structured_tamper_refusals': len(checks), 'checks': checks,
              'literature_facility_month_records': 24, 'selected_source_cells': 168, 'source_assessors': 1,
              'new_measurements': 0, 'hourly_data_acquired': False, 'physical_validation': False, 'FND_source_changed': False}
    if check:
        assert receipt.read_bytes() == record.encoded(result)
    else:
        record.write(receipt, result)
    print({'status': 'PASS', 'artifacts': len(artifacts), 'dataset_manifests': 1, 'structured_tamper_refusals': len(checks)})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=['negative', 'contracts']); parser.add_argument('--check', action='store_true')
    args = parser.parse_args(); globals()[args.mode](args.check)
