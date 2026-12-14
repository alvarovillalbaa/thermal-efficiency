"""Unchanged finite/periodic/disturbance cases and the literal truncated tapes."""
from fractions import Fraction as Q
import kernel
import record


def inputs():
    heat, repeat, finite, inputs, card = record.parents()
    H, C, g, power = [Q(card[n]) for n in ['H_kw_K', 'C_kwh_K', 'internal_gain_kw', 'hp_on_heat_kw']]
    horizon = Q(inputs['horizon_h'])
    if min(H, C) <= 0 or min(g, power) < 0 or horizon != 48 or Q(inputs['weather_period_h']) != 24:
        raise ValueError('unchanged positive heating plant and periods')
    tapes = []
    for key, row in repeat['schedules'].items():
        on = kernel.on_time(row['period_h'], row['duty'], horizon)
        if on != Q(row['on_hours']) or key != row['source_case_id']:
            raise ValueError('literal source tape mean')
        tapes.append({'source_case_id': key, 'source_schedule_sha256': record.digest(row), 'on_hours': on,
            'scheduled_holds': row['scheduled_holds'], 'mean_net_input_kw': g+power*on/horizon,
            'maximum_absolute_net_input_kw': max(abs(g), abs(g+power)), 'repeat_dwell_status': row['repeat_dwell_status']})
    rows = []
    finite_by, repeat_by = [{r['case_id']: r for r in obj['cases']} for obj in [finite, repeat]]
    for old in heat['cases']:
        f, r = finite_by[old['case_id']], repeat_by[old['case_id']]
        if old['parent_finite_case_sha256'] != record.digest(f) or any(old[n] != f[n] or old[n] != r[n] for n in ['case_id', 'source_case_id', 'amplitude_K', 'initial_half_width_K']):
            raise ValueError('complete inherited case join')
        failed = old['status'] == 'NO_NONNEGATIVE_ROBUST_RADIUS'
        if failed != (f['status'] == 'VIOLATION_WITNESS') or old['zero_disturbance_admitted'] == failed:
            raise ValueError('source nominal status')
        rows.append({'case_id': old['case_id'], 'source_case_id': old['source_case_id'], 'air_c': Q(f['air_c']),
            'amplitude_K': Q(old['amplitude_K']), 'initial_half_width_K': Q(old['initial_half_width_K']),
            'nominal_failure': failed, 'source_heat_case_sha256': record.digest(old), 'source_finite_case_sha256': record.digest(f),
            'source_repeat_case_sha256': record.digest(r), 'certified_net_heat_lower_kw': None if failed else Q(old['radius_interval_kw'][0]),
            'repeat_dwell_status': old['repeat_dwell_status']})
    return heat, repeat, finite, inputs, card, tapes, rows
