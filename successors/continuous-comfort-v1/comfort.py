"""Continuous positive-part RC comfort integrals with outward Decimal bounds."""

from decimal import Context, Decimal as D, ROUND_FLOOR, ROUND_CEILING
from fractions import Fraction as F
from functools import lru_cache

LOW = Context(prec=60, rounding=ROUND_FLOOR)
HIGH = Context(prec=60, rounding=ROUND_CEILING)
ZERO = (D(0), D(0))
ONE = (D(1), D(1))
MAX_DEPTH = 44
MAX_NODES = 511


def point(x):
    if isinstance(x, bool): raise ValueError('finite numeric coefficient required')
    if isinstance(x, F): return rational(x)
    v = D.from_float(x) if isinstance(x, float) else D(x)
    if not v.is_finite(): raise ValueError('finite numeric coefficient required')
    return v, v


def rational(x):
    x = F(x)
    return LOW.divide(D(x.numerator), D(x.denominator)), HIGH.divide(D(x.numerator), D(x.denominator))
def add(a, b): return LOW.add(a[0], b[0]), HIGH.add(a[1], b[1])
def sub(a, b): return LOW.subtract(a[0], b[1]), HIGH.subtract(a[1], b[0])
def mul(a, b):
    return min(LOW.multiply(x, y) for x in a for y in b), max(HIGH.multiply(x, y) for x in a for y in b)
def div(a, b):
    if b[0] <= 0: raise ValueError('positive denominator required')
    return mul(a, (LOW.divide(D(1), b[1]), HIGH.divide(D(1), b[0])))
def positive(a): return max(D(0), a[0]), max(D(0), a[1])
def dump(a): return [str(x) for x in a]


@lru_cache(maxsize=65536)
def decay(argument):
    """Rational argument, directed positive Taylor plus geometric tail bound."""
    x = F(argument)
    if not 0 <= x <= 64: raise ValueError('exponential argument outside [0,64]')
    if x == 0: return ONE
    scales = 0
    while x > F(1, 4): x /= 2; scales += 1
    xb = rational(x); term = total = ONE
    for n in range(1, 33):
        term = div(mul(term, xb), point(n))
        total = add(total, term)
    omitted = div(mul(term, xb), point(33))
    remainder = div(omitted, sub(ONE, div(xb, point(34))))
    e = div(ONE, (total[0], HIGH.add(total[1], remainder[1])))
    for _ in range(scales): e = mul(e, e)
    return max(D(0), e[0]), min(D(1), e[1])


def state(start, equilibrium, rate, time):
    e = decay(rate * F(time))
    # Stable affine form also preserves an exact structural equilibrium.
    return add(equilibrium, mul(e, sub(start, equilibrium)))


def signed_integral(start, equilibrium, rate, a, z, boundary, sign):
    h = rational(z-a)
    k = div(sub(decay(rate*a), decay(rate*z)), rational(rate))
    integral = add(mul(sub(equilibrium, point(boundary)), h), mul(sub(start, equilibrium), k))
    return integral if sign == 1 else (integral[1].copy_negate(), integral[0].copy_negate())


def positive_integral(start, equilibrium, rate, duration, boundary, sign):
    """Each RC path is monotone; two endpoint boxes enclose every subinterval."""
    if sign not in (-1, 1): raise ValueError('deviation sign must be -1 or +1')
    total = hours = ZERO
    stack = [(F(0), duration, 0)]
    nodes = unresolved = 0
    while stack:
        a, z, depth = stack.pop(); nodes += 1
        if nodes > MAX_NODES: raise ValueError('comfort crossing-node budget exceeded')
        left, right = state(start,equilibrium,rate,a), state(start,equilibrium,rate,z)
        values = (min(left[0],right[0]), max(left[1],right[1]))
        deviation = sub(values, point(boundary)) if sign == 1 else sub(point(boundary), values)
        if deviation[1] <= 0: continue
        if deviation[0] > 0:
            total = add(total, positive(signed_integral(start,equilibrium,rate,a,z,boundary,sign)))
            hours = add(hours, rational(z-a))
        elif depth == MAX_DEPTH or max(HIGH.subtract(x[1],x[0]) for x in (left,right)) >= max(
                abs(HIGH.subtract(right[0],left[0])),abs(HIGH.subtract(right[1],left[1]))):
            # A crossing cell is bounded as an entire interval, not sampled.
            total = add(total, mul(positive(deviation), rational(z-a)))
            hours = add(hours, (D(0), rational(z-a)[1]))
            unresolved += 1
        else:
            middle = (a+z)/2
            stack.extend(((a,middle,depth+1),(middle,z,depth+1)))
    return total, hours, nodes, unresolved


def interval(start, capacity, conductance, outdoor, internal, heating, cooling,
             duration, lower, upper, occupied=True):
    if type(occupied) is not bool: raise ValueError('explicit occupancy required')
    C, H, h = F(capacity), F(conductance), F(duration)
    if min(C,H,h) <= 0 or F(lower) >= F(upper): raise ValueError('positive RC/duration and ordered band required')
    if not 0 <= H*h/C <= 64: raise ValueError('unsupported RC duration')
    if start[0] > start[1] or not all(x.is_finite() for x in start): raise ValueError('finite ordered initial state required')
    forcing = F(internal)+F(heating)-F(cooling)
    equilibrium = rational(F(outdoor)+forcing/H)
    rate = H/C
    end = state(start,equilibrium,rate,h)
    temperature = min(start[0],end[0]), max(start[1],end[1])
    # Maximum's lower witness must use endpoints, not the interval minimum.
    witnesses = [positive(sub(point(lower),x))[0] for x in (start,end)]
    witnesses += [positive(sub(x,point(upper)))[0] for x in (start,end)]
    maximum = max(witnesses), max(D(0), HIGH.subtract(point(lower)[1],temperature[0]), HIGH.subtract(temperature[1],point(upper)[0]))
    value = hours = ZERO; nodes = unresolved = 0
    if occupied:
        for boundary, sign in ((lower,-1),(upper,1)):
            integral, time, count, uncertain = positive_integral(start,equilibrium,rate,h,F(boundary),sign)
            value = add(value,integral); hours = add(hours,time); nodes += count; unresolved += uncertain
        hours = (max(D(0),hours[0]), min(rational(h)[1],hours[1]))
    else: maximum = ZERO
    stored = mul(rational(C),sub(end,start))
    input_energy = rational(forcing*h)
    environmental = mul(rational(-H),signed_integral(start,equilibrium,rate,F(0),h,F(outdoor),1))
    residual = sub(stored,add(input_energy,environmental))
    if not residual[0] <= 0 <= residual[1]: raise ValueError('zone energy identity excludes zero')
    return {'end':end,'comfort_Kh':value,'violation_h':hours,'maximum_deviation_K':maximum,
            'thermal_change_kWh':stored,'zone_input_kWh':input_energy,'envelope_exchange_kWh':environmental,'balance_residual_kWh':residual,
            'crossing_nodes':nodes,'terminal_crossing_cells':unresolved}
