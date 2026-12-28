"""Independently reconcile each old proof and both switched-capacity controls."""
from fractions import Fraction as Q

import record


def match(actual,expected,reason):
    record.need(record.encoded(actual) == record.encoded(expected),reason)


def control(config):
    c0,c1 = map(Q,config['capacitance_kwh_K'])
    h,sky = Q(config['conductance_kw_K']),Q(config['outdoor_c'])
    hot,cold = map(Q,config['equilibrium_c'])
    lower,upper = map(Q,config['comfort_c'])
    delta = Q(config['smoothing_duration_h'])
    record.need(c0 == h == 1 and c1 == 2 and config['hold_h'] == 'ln(2)' and
                sky <= cold < hot and sky <= lower and 0 < delta < Q(1,2),'audit counterexample domain')
    # A complete first heating/cooling pair maps x to x/4+hot/4+cold/2.
    x0 = (hot+2*cold)/3
    x1 = (2*hot+cold)/3
    record.need(x0 == Q(config['initial_c']) and lower <= x0 < x1 <= upper,'exact reference fixed state and range')
    lo,hi = Q(0),Q(1)
    for _ in range(config['sqrt_bracket_bits']):
        m = (lo+hi)/2
        if 2*m*m < 1:
            lo = m
        else:
            hi = m
    peak = [(hot+cold+(x1-cold)*z)/2 for z in (lo,hi)]
    coefficient_gap = (c1-c0)/(c0*c1)
    total_ramp_measure = delta+delta
    error = total_ramp_measure*coefficient_gap*(hot-cold)
    smoothed = [peak[0]-error,peak[1]+error]
    record.need(peak[0] > upper and smoothed[0] > upper,'switching and continuous strict counterexamples')
    return {'source_control':config,'reference_cycle_c':[x0,x1,x0],
            'slow_hold_decay_interval':[lo,hi],'step_second_peak_interval_c':peak,
            'smoothed_second_peak_interval_c':smoothed,'smoothing_error_upper_K':error,
            'step_strict_lower_excess_K':peak[0]-upper,'smooth_strict_lower_excess_K':smoothed[0]-upper,
            'constant_box_comfortable':True,'arbitrary_step_capacity_refuted':True,'arbitrary_ac_capacity_refuted':True}


def evaluate(report,pin,study_sha,p):
    corner,source,card = record.parents()
    for key,value in record.header(pin,p,corner).items():
        match(report[key],value,'source-bound study header')
    low,high = map(Q,card['comfort_c'])
    x0 = Q(card['target_c'])
    max_air = None
    for case in source['cases']:
        sky,a,d = (Q(case[k]) for k in ('air_c','amplitude_K','initial_half_width_K'))
        record.need(min(a,d) >= 0 and a <= low-sky and d <= min(x0-low,high-x0),
                    'outdoor comparison and independent source initial state')
        max_air = sky+a if max_air is None else max(max_air,sky+a)
    match(report['largest_outdoor_upper_c'],max_air,'complete outdoor join')
    record.need(len(source['cases']) == p['cohort']['source_cases'],'all source cases')

    labels = {(True,True):'both',(True,False):'capacitance_only',(False,True):'conductance_only',(False,False):'neither'}
    certificate_types = {'CERTIFIED_ALL_CONSTANT_PARAMETER_MEMBERS','CERTIFIED_BY_TWO_CRITICAL_PLANTS'}
    witness_types = {'REFUTED_BY_NOMINAL_MEMBER','REFUTED_BY_PERIODIC_MEAN','REFUTED_BY_CRITICAL_PLANT'}
    decisions, sources = {},{}
    certified_layout = dict.fromkeys(labels.values(),0)
    motion_times = []
    for old,resolved,entry in zip(source['roles'],corner['roles'],report['roles'],strict=True):
        role = old['role_id']
        case = old['case_index']
        record.need((role,case,old['shape'],old['relative_radius'],old['status'],record.digest(old)) ==
                    (resolved['role_id'],resolved['case_index'],resolved['shape'],resolved['relative_radius'],
                     resolved['source_status'],resolved['source_role_sha256']),'original and corner roles match')
        c,C = map(Q,old['capacitance_interval_kwh_K'])
        h,H = map(Q,old['conductance_interval_kw_K'])
        record.need(c > 0 and C-c >= 0 and h > 0 and H-h >= 0,'valid source rectangle')
        method = resolved['status']
        record.need(method in certificate_types|witness_types,'accepted exact source result')
        if method == 'REFUTED_BY_NOMINAL_MEMBER':
            cw,hw = Q(card['C_kwh_K']),Q(card['H_kw_K'])
            record.need(source['cases'][case]['nominal_failure'] and c <= cw <= C and h <= hw <= H,
                        'legal nominal-member counterexample')
        if method == 'REFUTED_BY_PERIODIC_MEAN':
            w = old['mean_witness']
            cw,hw,t = (Q(w[k]) for k in ('capacitance_kwh_K','conductance_kw_K','periodic_mean_temperature_c'))
            record.need(c <= cw <= C and h <= hw <= H and (t < low or t > high),
                        'legal strict periodic-mean counterexample')
        if method in ('CERTIFIED_BY_TWO_CRITICAL_PLANTS','REFUTED_BY_CRITICAL_PLANT'):
            jobs = [corner['jobs'][j] for j in resolved['critical_job_ids']]
            record.need(len(jobs) == 2 and [Q(j['H_kw_K']) for j in jobs] == [h,H] and
                        all(j['source_case_index'] == case and Q(j['C_kwh_K']) == c for j in jobs),
                        'same two legal critical plants')
            if method == 'REFUTED_BY_CRITICAL_PLANT':
                j = resolved['witness_job_id']
                record.need(j in resolved['critical_job_ids'] and corner['jobs'][j]['status']=='CRITICAL_PLANT_REFUTED',
                            'legal critical-plant counterexample')
            else:
                record.need(all(j['status']=='CRITICAL_PLANT_CERTIFIED_ALL_FUTURE' for j in jobs),
                            'two source barriers certified')
        fitted = method in certificate_types
        outcome = record.CERTIFIED if fitted else record.REFUTED
        variation = labels[bool(C-c),bool(H-h)]
        rate = Q(entry['capacitance_excess_decay_rate_per_h'])
        record.need(rate*c == h and str(rate) == entry['capacitance_excess_decay_rate_per_h'],
                    'exact per-role physical coefficient ratio')
        match(entry,{'role_id':role,'case_index':case,'corner_role_sha256':record.digest(resolved),
                     'source_status':method,'status':outcome,'variation':variation,
                     'capacitance_excess_decay_rate_per_h':rate},'complete variable-class role')
        decisions[outcome] = decisions.get(outcome,0)+1
        sources[method] = sources.get(method,0)+1
        if fitted:
            certified_layout[variation] += 1
            if c < C:
                motion_times.append(c/h)
    record.need(len(source['roles']) == p['cohort']['box_roles'],'all source box roles')
    record.need(sources == corner['counts']['role_statuses'],'all source proof classes retained')
    counts = {'source_cases':len(source['cases']),'box_roles':len(source['roles']),'dispositions':decisions,
              'inherited_proof_statuses':sources,'certified_by_variation':certified_layout,
              'certified_measurable_H':certified_layout['both']+certified_layout['conductance_only'],
              'certified_time_varying_C':certified_layout['both']+certified_layout['capacitance_only'],
              'authored_counterexamples':2}
    match(report['counts'],counts,'complete accounting')
    match(report['certified_capacitance_decay_time_h'],[min(motion_times),max(motion_times)],'all capacity decay times')
    match(report['control'],control(p['control']),'exact source-like counterexamples')
    return {'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,'counts':counts,
            'case_admissions_checked':len(source['cases']),'role_joins_and_rate_floors_checked':len(source['roles']),
            'parent_point_jobs_bound':len(corner['jobs']),'numerical_point_covers_rebuilt_here':False,
            'primary_study_imported':False,'formal_proof_checker':False,'physical_validation':False}
