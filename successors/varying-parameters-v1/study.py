"""Transfer constant-box verdicts by the positive temperature map."""
from collections import Counter
from fractions import Fraction as Q
from math import isqrt

import record

PASS = {'CERTIFIED_ALL_CONSTANT_PARAMETER_MEMBERS','CERTIFIED_BY_TWO_CRITICAL_PLANTS'}
FAIL = {'REFUTED_BY_NOMINAL_MEMBER','REFUTED_BY_PERIODIC_MEAN','REFUTED_BY_CRITICAL_PLANT'}
VARIATION = {(False,False):'neither',(True,False):'capacitance_only',
             (False,True):'conductance_only',(True,True):'both'}


def box_parameters(row):
    c,C = map(Q,row['capacitance_interval_kwh_K'])
    h,H = map(Q,row['conductance_interval_kw_K'])
    record.need(0 < c <= C and 0 < h <= H,'positive closed parameter interval')
    return h/c,VARIATION[c<C,h<H]


def admit_case(case,card):
    low,high = map(Q,card['comfort_c'])
    start,width = Q(card['target_c']),Q(case['initial_half_width_K'])
    sky = Q(case['air_c'])+Q(case['amplitude_K'])
    record.need(Q(case['amplitude_K']) >= 0 and width >= 0 and sky <= low and
                low <= start-width <= start+width <= high,'cold outdoor and closed initial band')
    return sky


def authored_witness(config):
    c,C = map(Q,config['capacitance_kwh_K'])
    h,sky = Q(config['conductance_kw_K']),Q(config['outdoor_c'])
    on,off = map(Q,config['equilibrium_c'])
    low,high = map(Q,config['comfort_c'])
    x0 = Q(config['initial_c'])
    smooth = Q(config['smoothing_duration_h'])
    bits = config['sqrt_bracket_bits']
    record.need((c,C,h) == (1,2,1) and config['hold_h'] == 'ln(2)' and 0 < smooth < Q(1,2) and
                2 <= bits <= 100 and sky <= min(low,off) < on,'authored control domain')
    decay = Q(1,2)
    x1 = on+(x0-on)*decay
    x2 = off+(x1-off)*decay
    record.need(x2 == x0 and low <= x0 < x1 <= high,'reference cycle inside closed band')
    den = 1<<bits
    floor = isqrt(den*den//2)
    slow = [Q(floor,den),Q(floor+1,den)]
    record.need(slow[0]**2 < decay < slow[1]**2,'authored slow-decay bracket')
    after_off = [off+(x1-off)*v for v in slow]
    jump_peak = [on+(v-on)*decay for v in after_off]
    # Two ramps differ from the switched rate for at most two smoothing windows.
    error = 2*smooth*(1/c-1/C)*(on-off)
    smooth_peak = [jump_peak[0]-error,jump_peak[1]+error]
    record.need(jump_peak[0] > high and smooth_peak[0] > high,'two strict variable-capacitance failures')
    return {'source_control':config,'reference_cycle_c':[x0,x1,x2],
            'slow_hold_decay_interval':slow,'step_second_peak_interval_c':jump_peak,
            'smoothed_second_peak_interval_c':smooth_peak,'smoothing_error_upper_K':error,
            'step_strict_lower_excess_K':jump_peak[0]-high,'smooth_strict_lower_excess_K':smooth_peak[0]-high,
            'constant_box_comfortable':True,'arbitrary_step_capacity_refuted':True,'arbitrary_ac_capacity_refuted':True}


def run(pin,p):
    corner,box,card = record.parents()
    outdoor = [admit_case(c,card) for c in box['cases']]
    dispositions, certified_motion, inherited = Counter(),Counter(),Counter()
    roles = []
    for r,v in zip(box['roles'],corner['roles'],strict=True):
        record.need(r['role_id'] == v['role_id'] and r['case_index'] == v['case_index']
                    and r['status'] == v['source_status'] and record.digest(r) == v['source_role_sha256'],
                    'same original/corner role')
        source_status = v['status']
        record.need(source_status in (PASS|FAIL),'resolved source proof')
        rate,variation = box_parameters(r)
        passed = source_status in PASS
        status = record.CERTIFIED if passed else record.REFUTED
        roles.append({'role_id':r['role_id'],'case_index':r['case_index'],'corner_role_sha256':record.digest(v),
                      'source_status':source_status,'status':status,'variation':variation,
                      'capacitance_excess_decay_rate_per_h':rate})
        dispositions[status] += 1
        inherited[source_status] += 1
        if passed:
            certified_motion[variation] += 1
    record.need(len(outdoor) == p['cohort']['source_cases'] and len(roles) == p['cohort']['box_roles'],
                'complete registered matrix')
    rate = [r['capacitance_excess_decay_rate_per_h'] for r in roles if r['status'] == record.CERTIFIED
            and r['variation'] in ('capacitance_only','both')]
    return {**record.header(pin,p,corner),'roles':roles,'control':authored_witness(p['control']),
            'largest_outdoor_upper_c':max(outdoor),
            'certified_capacitance_decay_time_h':[1/max(rate),1/min(rate)],
            'counts':{'source_cases':len(outdoor),'box_roles':len(roles),'dispositions':dict(dispositions),
                      'inherited_proof_statuses':dict(inherited),'certified_by_variation':dict(certified_motion),
                      'certified_measurable_H':certified_motion['both']+certified_motion['conductance_only'],
                      'certified_time_varying_C':certified_motion['both']+certified_motion['capacitance_only'],
                      'authored_counterexamples':2}}
