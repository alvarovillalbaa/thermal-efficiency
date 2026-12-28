"""Reassess all old open boxes using exact critical-plant reduction."""
import argparse
import json
import kernel
import record
import source

FLAGS = {'exact_two_critical_plant_reduction': True, 'capacity_filter_is_a_proof_identity': True,
    'old_unresolved_roles_reassessed': True, 'old_frozen_reports_rewritten': False,
    'plant_or_commands_retuned': False, 'feedback_controller_added': False, 'time_varying_capacitance_claimed': False,
    'physical_parameter_uncertainty_identified': False, 'maximal_actual_parameter_radius_identified': False,
    'electricity_or_savings_evaluated': False, 'physical_validation': False, 'native_or_consumer_admission': False,
    'new_measurements': 0, 'operating_authority': 'none'}


def roles(prior, jobs, links):
    by = {x['role_id']: x for x in links}
    rows = []
    for old in prior['roles']:
        ids, witness = [], None
        status = old['status']
        if status == 'PARAMETER_BOX_UNRESOLVED':
            ids = by[old['role_id']]['critical_job_ids']
            kinds = [jobs[j]['status'] for j in ids]
            if 'CRITICAL_PLANT_REFUTED' in kinds:
                status = 'REFUTED_BY_CRITICAL_PLANT'
                witness = ids[kinds.index('CRITICAL_PLANT_REFUTED')]
            elif kinds == ['CRITICAL_PLANT_CERTIFIED_ALL_FUTURE']*2:
                status = 'CERTIFIED_BY_TWO_CRITICAL_PLANTS'
            else:
                status = 'PARAMETER_BOX_STILL_UNRESOLVED'
        rows.append({'role_id': old['role_id'], 'case_index': old['case_index'], 'source_role_sha256': record.digest(old),
            'source_status': old['status'], 'shape': old['shape'], 'relative_radius': old['relative_radius'],
            'critical_job_ids': ids, 'witness_job_id': witness, 'status': status})
    return rows


def run(pin, p):
    prior, repeat, finite, card, inputs = record.parents()
    plans, links = source.plans(prior, repeat, card, inputs)
    jobs = []
    for plan in plans:
        jobs.append(kernel.execute(plan, p))
        print('critical plant '+str(len(jobs))+'/'+str(len(plans))+': '+jobs[-1]['status'], flush=True)
    rows = roles(prior, jobs, links)
    counts = record.counts(jobs, rows, links)
    if any(counts[k] != v for k, v in p['cohort'].items()):
        raise ValueError('whole registered two-corner cohort')
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': record.PINS,
        'source_cases_sha256': record.digest(prior['cases']), 'source_box_roles_sha256': record.digest(prior['roles']),
        'source_schedules_sha256': record.digest(repeat['schedules']), 'source_card_sha256': record.digest(card),
        'source_inputs_sha256': record.digest(inputs), 'jobs': jobs, 'corner_links': links, 'roles': rows,
        'counts': counts, 'units': p['units'], 'limits': p['limits'], **FLAGS}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    args = cli.parse_args()
    p = record.checked(args.freeze_sha256)
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-study-attempt.json', {'freeze_sha256': args.freeze_sha256, 'preserve_on_failure': True})
    result = run(args.freeze_sha256, p)
    path = record.HERE/'results/study.json'
    if args.mode == 'capture':
        record.write(path, result)
    elif record.sha(path) != args.study_sha256 or path.read_bytes() != record.encoded(result):
        raise ValueError('exact two-corner study replay differs')
    print(json.dumps({'status': 'PASS', 'sha256': record.sha(path), 'counts': result['counts']}, sort_keys=True))
