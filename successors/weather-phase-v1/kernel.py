"""Sharp universal-phase RC envelopes; all numerical bounds are rational."""
from fractions import Fraction as Q
from functools import lru_cache
from math import isqrt


def outward(v, bits=64):
    s = 2**bits
    return [Q(v[0].numerator*s//v[0].denominator, s), Q(-((-v[1].numerator*s)//v[1].denominator), s)]


def times(a, b):
    v = [x*y for x in a for y in b]
    return [min(v), max(v)]


def divide(a, b):
    if b[0] <= 0:
        raise ValueError('positive denominator')
    return times(a, [1/b[1], 1/b[0]])


def atan_bounds(x, n=64):
    if not 0 < x < 1 or n < 1:
        raise ValueError('arctangent domain')
    s = sum(((-1)**k*x**(2*k+1)/Q(2*k+1) for k in range(n)), Q(0))
    t = s+(-1)**n*x**(2*n+1)/Q(2*n+1)
    return [min(s, t), max(s, t)]


def pi_bounds():
    a, b = atan_bounds(Q(1, 5)), atan_bounds(Q(1, 239))
    return outward([16*a[0]-4*b[1], 16*a[1]-4*b[0]], 120)


def sqrt_bounds(x):
    if x < 0:
        raise ValueError('nonnegative square root')
    scale = 2**100
    n = isqrt((x.numerator*scale**2)//x.denominator)
    lo = Q(n, scale)
    return [lo, lo if lo**2 == x else Q(n+1, scale)]


def gain(C, H, period):
    if min(C, H, period) <= 0:
        raise ValueError('positive RC and weather period')
    pi = pi_bounds(); b = [2*v*C/(period*H) for v in pi]
    inverse_square = [1/(1+b[1]**2), 1/(1+b[0]**2)]
    return [sqrt_bounds(inverse_square[0])[0], sqrt_bounds(inverse_square[1])[1]]


@lru_cache(maxsize=4096)
def decay(x):
    if not 0 <= x <= 6:
        raise ValueError('exponential domain')
    term = total = Q(1)
    for n in range(1, 65):
        term *= x/n; total += term
    tail = term*x/65/(1-x/66)
    return [1/(total+tail), 1/total]


def profile(air, source):
    C, H, heat, target, internal = (Q(source[k]) for k in ['C_kwh_K', 'H_kw_K', 'hp_on_heat_kw', 'target_c', 'internal_gain_kw'])
    low, high = map(Q, source['comfort_c']); air = Q(air)
    if min(C, H, heat) <= 0:
        raise ValueError('positive physical card')
    B = air+internal/H; span = heat/H; d = (target-B)/span
    if not B < low < target < high < B+span or not 0 < d < 1:
        raise ValueError('monotonic cycle hypotheses')
    return {'air_c': air, 'C': C, 'H': H, 'Q': heat, 'B': B, 'span': span, 'd': d, 'target': target, 'low': low, 'high': high}


def temperatures(L, p):
    if L < 0:
        raise ValueError('nonnegative period')
    if L == 0:
        return [[p['target']]*2, [p['target']]*2]
    z = L*p['H']/p['C']; d = p['d']
    on, off, total = [decay(x) for x in [z*d, z*(1-d), z]]
    den = [1-total[1], 1-total[0]]
    low = divide([off[0]-total[1], off[1]-total[0]], den)
    high = divide([1-on[1], 1-on[0]], den)
    return [outward([p['B']+p['span']*v for v in a]) for a in [low, high]]


def query(L, p, A, G):
    if A < 0 or not 0 < G[0] <= G[1] <= 1:
        raise ValueError('nonnegative amplitude and admitted gain')
    base = temperatures(L, p)
    low = [base[0][0]-A*G[1], base[0][1]-A*G[0]]
    high = [base[1][0]+A*G[0], base[1][1]+A*G[1]]
    status = 'FEASIBLE' if low[0] >= p['low'] and high[1] <= p['high'] else 'INFEASIBLE' if low[1] < p['low'] or high[0] > p['high'] else 'UNRESOLVED'
    return {'period_h': L, 'zero_is_limit_only': L == 0, 'base_extrema_c': base, 'robust_extrema_c': [low, high], 'status': status}


def reserve(L, p, G):
    t = temperatures(L, p)
    margin = [min(t[0][0]-p['low'], p['high']-t[1][1]), min(t[0][1]-p['low'], p['high']-t[1][0])]
    return {'period_h': L, 'base_extrema_c': t, 'margin_K': margin,
            'amplitude_ceiling_K': divide(margin, G) if margin[0] >= 0 else None,
            'status': 'BASE_FEASIBLE' if margin[0] >= 0 else 'BASE_INFEASIBLE' if margin[1] < 0 else 'UNRESOLVED'}


def limit(p, A, G, protocol):
    lo, hi = Q(0), Q(protocol['upper_period_h']); queries = [query(lo, p, A, G)]
    if queries[0]['status'] == 'INFEASIBLE':
        return {'air_c': p['air_c'], 'amplitude_K': A, 'status': 'NO_POSITIVE_PERIOD', 'period_bracket_h': None, 'queries': queries}
    if queries[0]['status'] != 'FEASIBLE':
        raise ValueError('unresolved limiting modulator')
    queries.append(query(hi, p, A, G))
    if queries[-1]['status'] != 'INFEASIBLE':
        raise ValueError('upper-period exclusion required')
    for _ in range(protocol['maximum_bisections']):
        if hi-lo <= Q(protocol['period_bracket_width_h']):
            break
        mid = (lo+hi)/2; r = query(mid, p, A, G); queries.append(r)
        if r['status'] == 'FEASIBLE':
            lo = mid
        elif r['status'] == 'INFEASIBLE':
            hi = mid
        else:
            raise ValueError('unresolved period bisection')
    if hi-lo > Q(protocol['period_bracket_width_h']):
        raise ValueError('bisection cap')
    return {'air_c': p['air_c'], 'amplitude_K': A, 'status': 'BRACKETED', 'period_bracket_h': [lo, hi], 'queries': queries}
