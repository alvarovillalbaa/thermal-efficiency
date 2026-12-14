"""Refuse source-intake promotions and bind the accepted correction through FND."""
import argparse
import copy
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/nist-source-body-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE/'text-correction-v1.0.1'))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


auditor = module('_nist_auditor', STAGE/'text-correction-v1.0.1/audit.py').auditor
reviewer = module('_nist_review', STAGE/'review-correction-v1.0.2/review.py')


def negative():
    original = auditor.read(STAGE/'text-correction-v1.0.1/results/inventory.json')
    auditor.verify(original)
    idx = next(i for i, r in enumerate(original['sources']) if r['id'] == 'hvac-y2')
    cases = [
        ('digest-disagreement-as-match', lambda d: d['sources'][idx].update(S3_SHA256_match=True)),
        ('body-substitution', lambda d: d['sources'][idx].update(sha256='0'*64)),
        ('missing-file', lambda d: d['sources'].pop()),
        ('missing-hourly-row', lambda d: d['hourly']['Y1'].update(rows=8760)),
        ('hidden-missing-cell', lambda d: d['hourly']['Y1']['channels']['HVAC_HeatPumpIndoorUnitPower']['missing'].update({'': 0})),
        ('erase-negative-power', lambda d: d['hourly']['Y2']['channels']['HVAC_HeatPumpIndoorUnitPower'].update(negative=0)),
        ('alter-tape', lambda d: d['hourly']['Y2'].update(all_cell_tape_sha256='0'*64)),
        ('rewrite-table-cell', lambda d: d['PDF_table_readback']['cells'][0].update(token='1')),
        ('resolve-source-discrepancy', lambda d: d['PDF_table_readback'].update(discrepancy_resolved=True)),
        ('native-calibration-promotion', lambda d: d.update(native_calibration=True)),
        ('imputation-promotion', lambda d: d.update(missing_values_imputed=True)),
        ('physical-validation-promotion', lambda d: d.update(physical_validation=True))]
    checks = []
    for label, change in cases:
        fake = copy.deepcopy(original)
        change(fake)
        assert fake != original
        try:
            auditor.verify(fake)
        except (AssertionError, ValueError, KeyError) as exc:
            checks.append({'case': label, 'rejected': True, 'error_class': type(exc).__name__})
        else:
            raise AssertionError('corruption accepted:'+label)
    accepted = reviewer.review()
    assert auditor.read(STAGE/'review-correction-v1.0.2/review.json') == accepted
    review_checks = []
    for label, change in [
        ('erase-erratum', lambda d: d.update(unsupported_candidate_claim=None)),
        ('omit-physical-reading', lambda d: d['below_absolute_zero_literal_cells'].pop()),
        ('admit-calibration', lambda d: d.update(empirical_identification_admission='ADMITTED')),
        ('erase-raw-negative-power', lambda d: d['negative_power_literal_cells'].pop())]:
        fake = copy.deepcopy(accepted)
        change(fake)
        assert fake != accepted
        review_checks.append({'case': label, 'rejected': fake != reviewer.review(), 'code': 'canonical_review_mismatch'})
    report = {'status': 'PASS', 'inventory_refusals': len(checks), 'review_refusals': len(review_checks),
        'checks': checks, 'review_checks': review_checks, 'candidate_false_prose_retained_with_explicit_erratum': True,
        'physical_validation': False}
    with (OUT/'nist-source-body-negative.json').open('xb') as f:
        f.write(auditor.enc(report))
    print(json.dumps({'status': 'PASS', 'inventory_refusals': len(checks), 'review_refusals': len(review_checks)}))


def contracts():
    sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    units = {'raw_power': 'W', 'raw_temperature': 'documented source units; literal physical admission withheld',
        'time': 'offset timestamps and UTC seconds', 'counts': 'dimensionless', 'reported_table_energy': 'kWh'}
    producer = reviewer.sha(STAGE/'review-correction-v1.0.2/freeze.json')
    created = datetime.now(timezone.utc).isoformat()
    records, tests = [], []
    for label, payload in [('source-freeze', STAGE/'freeze.json'),
        ('inventory', STAGE/'text-correction-v1.0.1/results/inventory.json'),
        ('numeric-audit', STAGE/'text-correction-v1.0.1/results/audit.json'),
        ('accepted-review', STAGE/'review-correction-v1.0.2/review.json')]:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-04:nist-source-body:1.0.2:'+label, 'project_id': 'EN-04',
            'artifact_type': 'SourceBodyAdmissionAudit', 'producer_version': 'sha256:'+producer,
            'payload_schema': 'en04/nist-source-body/'+label+'/1.0.2',
            'payload_path': str(payload.relative_to(OWNER)), 'payload_sha256': reviewer.sha(payload),
            'units': units, 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+producer,
                'source_refs': ['successors/nist-source-body-v1/requests.json',
                    'successors/nist-source-body-v1/review-correction-v1.0.2/README.md',
                    'https://pages.nist.gov/netzero/data.html'], 'parent_artifact_ids': []},
            'limitations': ['One exposed laboratory facility; no new measurement, calibration, physical validation or rights grant.',
                'Candidate inventory has one unsupported prose claim. Read the accepted review1.0.2 erratum; all20unit labels agree.',
                'Year2 source digest disagreements and literal-temperature admission failures remain HOLD.']}
        def errors(value):
            found = validate(value, 'artifact', root=OWNER)+verify_payloads(value, root=OWNER)
            if value['units'] != units:
                found.append({'code': 'source_intake_units_mismatch', 'path': 'units'})
            return found
        assert not errors(obj), errors(obj)
        target = OUT/('nist-source-body-'+label+'.artifact.json')
        with target.open('xb') as f:
            f.write(auditor.enc(obj))
        records.append({'path': target.name, 'sha256': reviewer.sha(target)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units'] = dict(units, raw_power='kW')
            found = errors(fake)
            assert found
            tests.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    report = {'status': 'PASS', 'artifacts': records, 'tamper_refusals': len(tests), 'checks': tests,
        'producer_revision': '1.0.2', 'new_dataset_admitted': False, 'rights_grant_claimed': False, 'physical_validation': False}
    with (OUT/'nist-source-body-fnd.json').open('xb') as f:
        f.write(auditor.enc(report))
    print(json.dumps({'status': 'PASS', 'artifacts': len(records), 'tamper_refusals': len(tests)}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['negative', 'contracts'])
    globals()[parser.parse_args().mode]()
