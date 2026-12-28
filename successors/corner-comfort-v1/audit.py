"""Separate full-source joins and numerical certificate checking, not rediscovery."""
import argparse
import json
import independent
import record


def evaluate(s, pin, study_sha, p):
    prior, repeat, finite, card, inputs = record.parents()
    plans, links = independent.plans(prior, repeat, card, inputs)
    independent.need(len(s['jobs']) == len(plans), 'complete point-job list')
    checks = [independent.check_job(job, plan, p) for job, plan in zip(s['jobs'], plans, strict=True)]
    by = {x['role_id']: x for x in links}
    rows = []
    for role in prior['roles']:
        ids, witness, status = [], None, role['status']
        if role['role_id'] in by:
            ids = by[role['role_id']]['critical_job_ids']
            failures = [j for j in ids if s['jobs'][j]['status'] == 'CRITICAL_PLANT_REFUTED']
            if failures:
                status, witness = 'REFUTED_BY_CRITICAL_PLANT', failures[0]
            elif all(s['jobs'][j]['status'] == 'CRITICAL_PLANT_CERTIFIED_ALL_FUTURE' for j in ids):
                status = 'CERTIFIED_BY_TWO_CRITICAL_PLANTS'
            else:
                status = 'PARAMETER_BOX_STILL_UNRESOLVED'
        rows.append({'role_id': role['role_id'], 'case_index': role['case_index'], 'source_role_sha256': record.digest(role),
            'source_status': role['status'], 'shape': role['shape'], 'relative_radius': role['relative_radius'],
            'critical_job_ids': ids, 'witness_job_id': witness, 'status': status})
    counts = record.counts(s['jobs'], rows, links)
    expected = {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': record.PINS,
        'source_cases_sha256': record.digest(prior['cases']), 'source_box_roles_sha256': record.digest(prior['roles']),
        'source_schedules_sha256': record.digest(repeat['schedules']), 'source_card_sha256': record.digest(card),
        'source_inputs_sha256': record.digest(inputs), 'jobs': s['jobs'], 'corner_links': links, 'roles': rows,
        'counts': counts, 'units': p['units'], 'limits': p['limits'], 'exact_two_critical_plant_reduction': True,
        'capacity_filter_is_a_proof_identity': True, 'old_unresolved_roles_reassessed': True,
        'old_frozen_reports_rewritten': False, 'plant_or_commands_retuned': False, 'feedback_controller_added': False,
        'time_varying_capacitance_claimed': False, 'physical_parameter_uncertainty_identified': False,
        'maximal_actual_parameter_radius_identified': False, 'electricity_or_savings_evaluated': False,
        'physical_validation': False, 'native_or_consumer_admission': False, 'new_measurements': 0, 'operating_authority': 'none'}
    independent.need(record.encoded(s) == record.encoded(expected), 'complete role/source/claim reconstruction')
    independent.need(all(counts[k] == v for k, v in p['cohort'].items()), 'registered complete cohort')
    independent.need(sum(c['cover_leaves'] for c in checks) == counts['new_continuous_cover_leaves'], 'all new cover leaves counted')
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': study_sha, 'counts': counts,
        'critical_jobs_independently_checked': len(checks), 'critical_corner_links_rebuilt': 180, 'box_role_joins_rebuilt': 5832,
        'new_continuous_cover_leaves_checked': sum(c['cover_leaves'] for c in checks),
        'periodic_endpoints_checked': sum(c['periodic_endpoints'] for c in checks),
        'finite_witnesses_checked': sum(c['finite_witnesses'] for c in checks),
        'primary_kernel_source_or_study_imported': False, 'adaptive_discovery_reexecuted': False,
        'old_source_continuous_covers_reexecuted': False,
        'shared': 'Source data,I/O,Fraction,metadata,accepted arithmetic primitives and written RC comparison/filter theorem',
        'formal_proof_checker': False, 'physical_validation': False}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    if record.sha(record.HERE/'results/study.json') != args.study_sha256:
        raise ValueError('external study identity')
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-audit-attempt.json', {'study_sha256': args.study_sha256, 'preserve_on_failure': True})
    result = evaluate(record.load(record.HERE/'results/study.json'), args.freeze_sha256, args.study_sha256, p)
    path = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(path, result)
    elif record.sha(path) != args.audit_sha256 or path.read_bytes() != record.encoded(result):
        raise ValueError('exact two-corner audit replay differs')
    print(json.dumps({'status': 'PASS', 'sha256': record.sha(path), 'counts': result['counts']}, sort_keys=True))
