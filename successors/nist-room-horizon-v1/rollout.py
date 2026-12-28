"""Build supported forecast windows and advance states without new room inputs."""

from collections import Counter, defaultdict
from datetime import timedelta
from fractions import Fraction
from hashlib import sha256
from typing import NamedTuple


HOUR = timedelta(hours=1)


class Edge(NamedTuple):
    room: Fraction
    target: Fraction
    outdoor: Fraction
    power: Fraction
    duct: Fraction
    regime: str


def features(edge):
    return {'external_gradient_K':edge.outdoor-edge.room,'power_kW':edge.power,'supply_minus_return_K':edge.duct}


def supported(stamps, edges, boundaries, horizons, encoded):
    start,cut,end = boundaries
    periods = defaultdict(list)
    outcomes = Counter()
    tape = sha256()
    for h in horizons:
        for origin in stamps[:-1]:
            ending = origin+HOUR*h
            phase = 'train' if start<=origin<ending<cut else 'test' if cut<=origin<ending<end else 'partition_edge'
            path = [edges.get(origin+HOUR*i) for i in range(h)]
            if phase=='partition_edge':
                status = 'partition_edge'
            elif None in path:
                status = 'incomplete_edges'
            else:
                statuses = {e.regime for e in path}
                status = ('all_low' if statuses=={'low_to_low'} else
                          'all_high' if statuses=={'high_to_high'} else 'threshold_crossing')
                periods[h,phase].append((status, path))
            outcomes[f'{h}/{phase}/{status}'] += 1
            tape.update(encoded([h,origin.isoformat(),phase,status]))
    return periods,dict(outcomes),tape.hexdigest()


def recursive(card, origin, drivers):
    value = origin
    coefficients = card['coefficients']
    for step in drivers:
        value += (card['intercept_K'] + coefficients['external_gradient_K']*(step.outdoor-value) +
                  coefficients.get('power_kW',0)*step.power +
                  coefficients.get('supply_minus_return_K',0)*step.duct)
    return value
