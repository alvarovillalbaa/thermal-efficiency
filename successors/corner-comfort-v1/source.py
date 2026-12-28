"""All old roles with explicit lower-C extreme-H plans; no tape retuning."""
from fractions import Fraction as Q
import record


def plans(prior, repeat, card, inputs):
    low, high = map(Q, card['comfort_c'])
    if any(Q(c['air_c'])+Q(c['amplitude_K']) > low for c in prior['cases']):
        raise ValueError('outdoor-upper comparison hypothesis')
    jobs, links, index = [], [], {}
    for role in prior['roles']:
        if role['status'] != 'PARAMETER_BOX_UNRESOLVED':
            continue
        case = prior['cases'][role['case_index']]
        tape = repeat['schedules'][case['source_case_id']]
        members = []
        for H in role['conductance_interval_kw_K']:
            C = role['capacitance_interval_kwh_K'][0]
            key = (role['case_index'], C, H)
            if key not in index:
                index[key] = len(jobs)
                jobs.append({'job_id': len(jobs), 'source_case_index': role['case_index'], 'case_id': case['case_id'],
                    'source_case_sha256': record.digest(case), 'source_tape_sha256': record.digest(tape),
                    'source_case_id': case['source_case_id'], 'C_kwh_K': C, 'H_kw_K': H,
                    'air_c': case['air_c'], 'amplitude_K': case['amplitude_K'], 'initial_half_width_K': case['initial_half_width_K'],
                    'heat_period_h': tape['period_h'], 'duty': tape['duty'], 'scheduled_holds': tape['scheduled_holds'],
                    'target_c': card['target_c'], 'comfort_c': card['comfort_c'], 'internal_gain_kw': card['internal_gain_kw'],
                    'hp_on_heat_kw': card['hp_on_heat_kw'], 'horizon_h': inputs['horizon_h'], 'weather_period_h': inputs['weather_period_h']})
            members.append(index[key])
        links.append({'role_id': role['role_id'], 'source_role_sha256': record.digest(role), 'critical_job_ids': members})
    if (len(jobs), len(links)) != (114, 90):
        raise ValueError('whole unresolved corner cohort')
    return jobs, links
