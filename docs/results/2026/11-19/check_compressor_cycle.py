"""Final-source full-report corruption controls and read-only FND integration."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent; OWNER = OUT.parents[3]; STAGE = OWNER/'successors/compressor-cycle-v1'
sys.path.insert(0, str(STAGE))
import common
import audit
from analyze_compressor_cycle import FREEZE, STUDY, AUDIT


def save_or_check(name, value, check):
    path = OUT/name
    if check:
        assert path.read_bytes() == common.encoded(value), name
    else:
        common.write(path, value)


def negative(check):
    p = common.checked(FREEZE); inputs = common.load(STAGE/'inputs.json')
    assert common.sha(STAGE/'results/study.json') == STUDY and common.sha(STAGE/'results/audit.json') == AUDIT
    report = common.load(STAGE/'results/study.json'); checks = []
    def variant(name, fn):
        bad = deepcopy(report); fn(bad)
        try:
            audit.verify(bad, p, inputs, FREEZE, STUDY)
        except ValueError as exc:
            checks.append({'mutation': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError('forged complete report accepted: '+name)
    variant('profile_removed', lambda r: r['profiles'].pop())
    variant('dwell_case_removed', lambda r: r['dwell_cases'].pop())
    variant('startup_slot_removed', lambda r: r['startup_rows'].pop())
    variant('global_period_bracket_forged', lambda r: r['profiles'][0]['period_bracket_h'].__setitem__(1, Q(100)))
    variant('midpoint_query_omitted', lambda r: r['profiles'][0]['queries'].pop())
    variant('temperature_enclosure_shifted', lambda r: r['profiles'][0]['queries'][2]['temperatures'].__setitem__('max_c', [Q(0)]*2))
    variant('infeasible_cycle_promoted', lambda r: next(c for c in r['dwell_cases'] if c['status'] == 'INFEASIBLE').__setitem__('status', 'FEASIBLE'))
    variant('unavailable_energy_invented', lambda r: next(c for c in r['startup_rows'] if c['status'] != 'AVAILABLE').__setitem__('optimum', {'gain': Q(1)}))
    variant('startup_energy_omitted_from_ledger', lambda r: next(c for c in r['startup_rows'] if c['status'] == 'AVAILABLE' and c['startup_energy_kwh'] > 0)['witness']['electrical_components'].__setitem__('startup_kwh', Q(0)))
    variant('peak_replaced_by_average', lambda r: next(c for c in r['startup_rows'] if c['status'] == 'AVAILABLE')['optimum'].__setitem__('cycle_peak_kw', Q(0)))
    variant('physical_validation_promoted', lambda r: r.__setitem__('physical_validation', True))
    variant('analytic_phase_promoted_to_emitted_commands', lambda r: r.__setitem__('finite_hardware_commands_emitted', True))
    assert 'kernel' not in sys.modules and 'study' not in sys.modules
    value = {'status': 'PASS', 'complete_report_tamper_rejections': len(checks), 'checks': checks,
             'primary_physics_modules_imported': False, 'source_sha256': common.sha(Path(__file__)),
             'scope': 'Twelve specific complete-report mutations;not an exhaustive checker or formal proof.'}
    save_or_check('compressor-cycle-negative-reports.json', value, check)
    print({'status': 'PASS', 'complete_report_tamper_rejections': len(checks)})


def contracts(check):
    common.checked(FREEZE)
    sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    envelopes = []; controls = []
    for role, path in [('freeze', STAGE/'freeze.json'), ('source-binding', STAGE/'source-binding.json'),
                       ('study', STAGE/'results/study.json'), ('audit', STAGE/'results/audit.json'), ('analysis', OUT/'compressor-cycle-analysis.json')]:
        name = 'compressor-cycle-'+role+'.artifact.json'
        created = common.load(OUT/name)['provenance']['created_at'] if check else datetime.now(timezone.utc).isoformat()
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-04:compressor-cycle:1.0.0:'+role,
               'artifact_type': 'PeriodicCompressor'+role.title(), 'project_id': 'EN-04', 'producer_version': 'sha256:'+FREEZE,
               'evidence_class': 'derived', 'payload_path': str(path.relative_to(OWNER)), 'payload_sha256': common.sha(path),
               'payload_schema': 'en04/compressor-cycle-'+role+'/1.0.0',
               'units': {'temperature': 'degC', 'time': 'h', 'power': 'kW', 'energy': 'kWh'},
               'provenance': {'created_at': created, 'producer_revision': 'sha256:'+FREEZE,
                              'source_refs': ['urn:sha256:'+FREEZE, 'urn:sha256:'+STUDY, 'urn:sha256:'+AUDIT],
                              'parent_artifact_ids': [] if role == 'freeze' else ['EN-04:compressor-cycle:1.0.0:freeze']},
               'limitations': ['Authored constant-forcing one-on/one-off periodic family,source RC/COP/auxiliaries and invented dwell/startup stress cards;no measured device or fitted cycling loss.',
                               'Continuous period exclusion and optimal mean input are conditional on the written equations. Exact enclosures are arithmetic bounds,not empirical confidence intervals or a formal proof assistant.',
                               'Phase rotation analytically matches initial/terminal20C and useful heat;no finite hardware command or source48htrajectory replay was emitted.',
                               'Unavailable/infeasible cases remain. Lower mean input cannot establish an instantaneous cap,annual efficiency,hardware qualification or downstream offer admission.',
                               'No installation,source export,fresh-install proof,publication,real plant experiment or operating authority. FND validates structure/raw integrity,not physical truth.']}
        assert not validate(obj, 'artifact', root=OWNER), validate(obj, 'artifact', root=OWNER)
        assert not verify_payloads(obj, root=OWNER)
        save_or_check(name, obj, check); envelopes.append({'role': role, 'path': name, 'sha256': common.sha(OUT/name)})
        for key, value in [('payload_sha256', '0'*64), ('payload_path', '../escape.json'), ('schema_version', '99')]:
            bad = deepcopy(obj); bad[key] = value; errors = validate(bad, 'artifact', root=OWNER)
            assert errors; controls.append({'role': role, 'mutation': key, 'rejected': True, 'errors': errors})
    save_or_check('compressor-cycle-fnd.json', {'status': 'PASS', 'envelopes': envelopes, 'tamper_rejections': len(controls),
                  'checks': controls, 'FND_source_changed': False, 'physical_validation': False, 'operating_authority': 'none'}, check)
    print({'status': 'PASS', 'envelopes': len(envelopes), 'tamper_rejections': len(controls)})


def native(check):
    sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
    from research_contracts import validate, validate_bundle
    count = 0
    for path in sorted((OWNER/'results/contracts').glob('*.json')):
        if path.name == 'bundle.json':
            continue
        value = common.load(path)
        kind = 'artifact' if path.name.endswith('.artifact.json') else 'result' if path.name.endswith('.result.json') else path.stem
        assert not validate(value, kind, root=OWNER), path
        count += 1
    bundle = common.load(OWNER/'results/contracts/bundle.json')
    assert not validate_bundle(bundle, root=OWNER)
    changed = deepcopy(bundle); changed['result']['arm_id'] = 'unregistered'
    assert validate_bundle(changed, root=OWNER)
    save_or_check('compressor-cycle-native-integrity.json', {'status': 'PASS', 'native_envelopes': count,
                  'native_linked_bundle': 'PASS', 'native_bundle_tamper_refusal': True,
                  'old_dated_contract_receipt_overwritten': False, 'source_export_or_fresh_installation': False}, check)
    print({'status': 'PASS', 'native_envelopes': count, 'native_bundle': 'PASS'})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('mode', choices=('negative', 'contracts', 'native'))
    parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    if args.mode == 'negative':
        negative(args.check)
    elif args.mode == 'contracts':
        contracts(args.check)
    else:
        native(args.check)
