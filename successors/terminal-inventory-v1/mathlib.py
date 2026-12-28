"""Finite affine-map fixed points; interval comparisons retain boundaries."""
from collections import Counter
from fractions import Fraction as Q
from functools import lru_cache
import record


def add(x, y):
    return (x[0]+y[0], x[1]+y[1])


def neg(x):
    return (-x[1], -x[0])


def sub(x, y):
    return add(x, neg(y))


def mul(x, y):
    values = [a*b for a in x for b in y]
    return (min(values), max(values))


def div(x, y):
    if y[0] <= 0 <= y[1]:
        raise ValueError('division across zero')
    return mul(x, (Q(1)/y[1], Q(1)/y[0]))


def scale(x, q):
    return mul(x, (q, q))


def absolute(x):
    return (Q(0) if x[0] <= 0 <= x[1] else min(abs(x[0]), abs(x[1])), max(abs(x[0]), abs(x[1])))


def residual_status(lower, upper):
    if lower[0] > 0:
        return 'ALL_POSITIVE'
    if upper[1] < 0:
        return 'ALL_NEGATIVE'
    if lower == (0, 0) and upper == (0, 0):
        return 'IDENTICALLY_ZERO'
    if lower[1] < 0 < upper[0]:
        return 'BOTH_SIGNS'
    return 'BOUNDARY_UNRESOLVED'


def band_status(center, radius, rho):
    ac = absolute(center)
    if ac[1]+radius[1] <= rho:
        return 'ALL_PHASE_INITIALS_IN_BAND'
    if ac[0]-radius[1] > rho:
        return 'NO_PHASE_INITIAL_IN_BAND'
    if ac[1]-radius[0] < rho and ac[0]+radius[0] > rho:
        return 'SOME_PHASES_ONLY'
    return 'BOUNDARY_UNRESOLVED'


def comfort_status(lower, upper, comfort):
    if lower[0] >= comfort[0] and upper[1] <= comfort[1]:
        return 'CERTIFIED_ALL_PHASES'
    if lower[1] < comfort[0] or upper[0] > comfort[1]:
        return 'VIOLATION_WITNESS'
    return 'BOUNDARY_UNRESOLVED'


class Engine:
    def __init__(self, secondary=False):
        self.secondary = secondary
        self.lib = record.arithmetic(secondary)
        self.decay = lru_cache(maxsize=8192)(self.lib.exp_negative if secondary else self.lib.decay)

    def step(self, state, eq, duration, tau):
        if self.secondary:
            return tuple(self.lib.affine_map(state, eq, duration, tau))
        return tuple(self.lib.step(state, eq, duration, tau))

    def gain(self, tau, period):
        if not self.secondary:
            return tuple(self.lib.gain(tau, period))
        beta = scale(tuple(self.lib.independent_pi()), 2*tau/period)
        return tuple(self.lib.square_root(div((Q(1), Q(1)), add((Q(1), Q(1)), mul(beta, beta)))))

    def holds(self, period, duty, horizon):
        if self.secondary:
            return [(h['left'], h['right'], h['on']) for h in self.lib.holds(period, duty, horizon)]
        return [(h['left_h'], h['right_h'], h['on']) for h in self.lib.schedule(period, duty, horizon)]

    def path(self, *, period, duty, horizon, tau, target, base, span):
        holds = self.holds(period, duty, horizon)
        assert holds and holds[0][0] == 0 and holds[-1][1] == horizon
        assert len(holds) <= 4096
        nominal = (target, target)
        nodes = [(Q(0), nominal)]
        on_hours = Q(0)
        previous = Q(0)
        for left, right, on in holds:
            assert left == previous and right > left
            nominal = self.step(nominal, base+span*on, right-left, tau)
            nodes.append((right, nominal))
            on_hours += (right-left)*on
            previous = right
        decay = self.decay(horizon/tau)
        denominator = sub((Q(1), Q(1)), decay)
        assert denominator[0] > 0
        delta = sub(nominal, (target, target))
        center = div(delta, denominator)
        if self.secondary:
            state = add((target, target), center)
            closed = [state]
            for left, right, on in holds:
                state = self.step(state, base+span*on, right-left, tau)
                closed.append(state)
        else:
            closed = [add(value, mul(self.decay(t/tau), center)) for t, value in nodes]
        lo = (min(v[0] for v in closed), min(v[1] for v in closed))
        hi = (max(v[0] for v in closed), max(v[1] for v in closed))
        assert max(closed[0][0], closed[-1][0]) <= min(closed[0][1], closed[-1][1])
        return {
            'period_h': period, 'duty': duty, 'horizon_h': horizon,
            'scheduled_holds': len(holds), 'endpoints_examined': len(closed),
            'on_hours': on_hours, 'last_hold_h': holds[-1][1]-holds[-1][0],
            'last_hold_on': bool(holds[-1][2]),
            'terminal_nominal_c': nominal, 'nominal_residual_K': delta,
            'decay': decay, 'one_minus_decay': denominator,
            'closing_center_offset_K': center,
            'closed_base_min_c': lo, 'closed_base_max_c': hi,
            'closed_initial_c': closed[0], 'closed_terminal_c': closed[-1],
            'closed_mean_temperature_c': base+span*on_hours/horizon,
            'closure': 'exact_symbolic_fixed_point;enclosure_midpoint_is_not_an_exact_state',
        }


def sources():
    inputs = record.load(record.PARENT/'inputs.json')
    card = record.load(record.OWNER/inputs['source_inputs'])
    weather = record.load(record.OWNER/inputs['source_weather_study'])['cases']
    parents = record.load(record.PARENT/'results/study.json')['cases']
    assert len(parents) == 324 and len(weather) == 108
    assert Q(inputs['horizon_h']) == 48 and Q(inputs['weather_period_h']) == 24
    assert Q(inputs['initial_temperature_center_c']) == Q(card['target_c'])
    assert Counter(c['status'] for c in parents) == {'CERTIFIED_ALL_PHASES': 22, 'VIOLATION_WITNESS': 302}
    return inputs, card, weather, parents


def analyze(secondary=False):
    inputs, card, weather, parents = sources()
    C, H, heat, target, gain = [Q(card[k]) for k in ['C_kwh_K', 'H_kw_K', 'hp_on_heat_kw', 'target_c', 'internal_gain_kw']]
    tau, horizon, weather_period = C/H, Q(inputs['horizon_h']), Q(inputs['weather_period_h'])
    assert horizon/weather_period == 2 and horizon/tau <= 2
    engine = Engine(secondary)
    response_gain = engine.gain(tau, weather_period)
    comfort = [Q(v) for v in card['comfort_c']]
    parent_by_id = {c['case_id']: c for c in parents}
    assert len(parent_by_id) == 324
    paths, cases, seen = {}, [], set()
    for source in weather:
        sid, amp = source['case_id'], Q(source['amplitude_K'])
        period = Q(source['minimum_period_query']['period_h'])
        for rho in map(Q, inputs['initial_half_width_K']):
            cid = sid+':A:'+str(amp)+':rho:'+str(rho)
            parent = parent_by_id[cid]
            assert cid not in seen
            seen.add(cid)
            assert Q(parent['amplitude_K']) == amp and Q(parent['initial_half_width_K']) == rho
            assert Q(parent['period_h']) == period and parent['source_case_id'] == sid
            duty = Q(parent['duty'])
            air = Q(source['air_c'])
            if sid not in paths:
                paths[sid] = engine.path(period=period, duty=duty, horizon=horizon, tau=tau,
                                         target=target, base=air+gain/H, span=heat/H)
            path = paths[sid]
            assert path['duty'] == duty and path['period_h'] == period
            radius = scale(response_gain, amp)
            residual_radius = mul(path['one_minus_decay'], add((rho, rho), radius))
            minimum = sub(path['nominal_residual_K'], residual_radius)
            maximum = add(path['nominal_residual_K'], residual_radius)
            initial_min = sub(path['closing_center_offset_K'], radius)
            initial_max = add(path['closing_center_offset_K'], radius)
            closed_min = sub(path['closed_base_min_c'], radius)
            closed_max = add(path['closed_base_max_c'], radius)
            bs = band_status(path['closing_center_offset_K'], radius, rho)
            cs = comfort_status(closed_min, closed_max, comfort)
            heat_input = heat*path['on_hours']
            internal = gain*horizon
            cases.append({
                'case_id': cid, 'source_case_id': sid, 'air_c': air, 'amplitude_K': amp,
                'initial_half_width_K': rho, 'parent_comfort_status': parent['status'],
                'independent_rectangle_terminal_residual_min_K': minimum,
                'independent_rectangle_terminal_residual_max_K': maximum,
                'independent_rectangle_terminal_sign': residual_status(minimum, maximum),
                'stored_heat_change_min_kWh': scale(minimum, C),
                'stored_heat_change_max_kWh': scale(maximum, C),
                'environmental_heat_min_kWh': sub(scale(minimum, C), (internal+heat_input, internal+heat_input)),
                'environmental_heat_max_kWh': sub(scale(maximum, C), (internal+heat_input, internal+heat_input)),
                'closing_initial_offset_min_K': initial_min, 'closing_initial_offset_max_K': initial_max,
                'closing_initial_band_support': bs, 'closing_family_comfort': cs,
                'closing_family_temperature_min_c': closed_min, 'closing_family_temperature_max_c': closed_max,
                'joint_all_phase_family_certified': bs == 'ALL_PHASE_INITIALS_IN_BAND' and cs == 'CERTIFIED_ALL_PHASES',
                'one_phase_independent_state_closes_all_phases': amp == 0,
                'closing_family_stored_heat_change_kWh': '0_exact_symbolic',
                'closing_family_environmental_heat_kWh': -internal-heat_input,
                'commanded_heat_kWh': heat_input, 'internal_heat_kWh': internal,
            })
    assert seen == set(parent_by_id) and len(paths) == 27
    counts = {
        'cases': len(cases), 'source_weather_roles': len(weather), 'schedules': len(paths),
        'endpoint_evaluations': sum(p['endpoints_examined'] for p in paths.values()),
        'parent_comfort': dict(Counter(c['parent_comfort_status'] for c in cases)),
        'terminal_sign': dict(Counter(c['independent_rectangle_terminal_sign'] for c in cases)),
        'closing_initial_band_support': dict(Counter(c['closing_initial_band_support'] for c in cases)),
        'closing_family_comfort': dict(Counter(c['closing_family_comfort'] for c in cases)),
        'joint_all_phase_family_certified': sum(c['joint_all_phase_family_certified'] for c in cases),
    }
    return {'version': record.VERSION, 'status': 'COMPLETE_MODEL_MATRIX', 'counts': counts,
            'daily_periodic_temperature_gain': response_gain, 'paths': paths, 'cases': cases,
            'new_measurements': 0, 'physical_validation': False, 'operating_authority': 'none',
            'independent_initial_rectangle_reclassified': False,
            'electricity_or_savings_evaluated': False, 'repeated_48h_control_admitted': False,
            'limits': 'Exact phase-correlated finite48h family only;band and comfort quantifiers separate;no midpoint initialization,no measured uncertainty,no downstream admission.'}
