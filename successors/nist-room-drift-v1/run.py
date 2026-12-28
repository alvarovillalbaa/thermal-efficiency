"""Fit and score one-hour room-temperature increments on joined NIST records."""

import argparse
from collections import Counter, defaultdict
import csv
from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q
from hashlib import md5, sha256
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def encoded(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(',', ':')) + '\n').encode()


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def instant(label):
    value = datetime.fromisoformat(label)
    need(value.utcoffset() is not None, 'UTC offset required')
    return value.astimezone(timezone.utc)


def sources(p, receipt):
    existing = {}
    for role, item in p['bound_existing'].items():
        path = OWNER / item['path']
        need(digest(path) == item['sha256'], f'unchanged existing {role}')
        existing[role] = path
    with existing['publisher_index'].open(newline='') as stream:
        listed = {row['#file']: row for row in csv.DictReader(stream)}
    with existing['metadata'].open(newline='') as stream:
        descriptions = {row['']: row for row in csv.DictReader(stream)}
    temperatures = [*p['indoor_columns'].values(), p['outdoor_column']]
    for name in temperatures + p['power_columns']:
        description = descriptions[name]
        unit = 'degrees C' if name in temperatures else 'W'
        need(description['Units'] == unit and description['Aggregation_Method'] == 'Average',
             f'documented units and hour aggregation: {name}')
    bodies = {'hvac': existing['hvac']}
    for role, item in receipt['bodies'].items():
        path = HERE / item['path']
        publisher = listed[item['url']]
        data = path.read_bytes()
        need(len(data) == item['bytes'] == int(publisher['bytes']) and
             sha256(data).hexdigest() == item['sha256'] == publisher['sha256hash'] and
             md5(data, usedforsecurity=False).hexdigest() == item['etag_md5'] == publisher['md5hash'] and
             item['HTTP_status_chain'] == [200], 'publisher and HTTP body agree')
        bodies[role] = path
    hp = listed['https://s3.amazonaws.com/nist-netzero/2014-data-files/HVAC-hour.csv']
    need(hp['sha256hash'] == p['bound_existing']['hvac']['sha256'], 'HVAC publisher SHA256')
    fields = {'indoor': temperatures[:-1], 'outdoor': temperatures[-1:], 'hvac': p['power_columns']}
    return bodies, fields


def number(text):
    text = text.strip()
    if text.lower() in ('', 'nan', 'na', 'inf', '-inf', '+inf', 'infinity', '-infinity', '+infinity'):
        return None
    need(re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?', text),
         'finite decimal token')
    return Q(text)


def table(path, fields):
    result = {}
    previous = None
    with path.open(newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames
        need(len(header) == len(set(header)) and {'Timestamp', *fields} <= set(header), 'registered table header')
        for index, row in enumerate(reader):
            label = row['Timestamp']
            at = instant(label)
            need(previous is None or at > previous, 'strictly increasing literal time')
            result[at] = (index, label, [number(row[k]) for k in fields])
            previous = at
    return result


def eligible(earlier, later, room, p):
    a, b = earlier['indoor'][2][room], later['indoor'][2][room]
    outside, = earlier['outdoor'][2]
    power = earlier['hvac'][2] + later['hvac'][2]
    if None in (a, b, outside, *power):
        return 'missing', None
    lower, upper = p['indoor_screen_degC']
    if not (lower <= a <= upper and lower <= b <= upper and
            p['outdoor_screen_degC'][0] <= outside <= p['outdoor_screen_degC'][1]):
        return 'temperature_screen', None
    if any(x < 0 for x in power):
        return 'negative_power', None
    if max(sum(power[:2]), sum(power[2:])) > p['low_power_limit_W']:
        return 'above_low_power_limit', None
    return 'eligible', (outside-a, b-a)


def cohort(p, tables):
    times = sorted(set().union(*(t.keys() for t in tables.values())))
    start, cut, end = (instant(p[key]) for key in ('start', 'cut', 'end'))
    rows = {name: defaultdict(list) for name in p['indoor_columns']}
    counters = {name: Counter() for name in p['indoor_columns']}
    tape = sha256()
    for a, b in zip(times, times[1:]):
        earlier = {role: t.get(a) for role, t in tables.items()}
        later = {role: t.get(b) for role, t in tables.items()}
        phase = 'train' if start <= a < b < cut else 'test' if cut <= a < b < end else 'partition_edge'
        missing = None in earlier.values() or None in later.values()
        for i, (name, stat) in enumerate(counters.items()):
            if phase == 'partition_edge':
                reason = phase
            elif b-a != timedelta(hours=1):
                reason = 'non_hourly'
            elif missing:
                reason = 'unmatched_source'
            else:
                reason, pair = eligible(earlier, later, i, p)
                if pair is not None:
                    month = earlier['indoor'][1][:7]
                    rows[name][phase].append((month, *pair))
            stat[f'{phase}/{reason}'] += 1
            tape.update(encoded([name, a.isoformat(), b.isoformat(), phase, reason]))
    known = {'source_rows': {key: len(data) for key, data in tables.items()}, 'union_hours': len(times),
             'joined_hours': sum(all(t in x for x in tables.values()) for t in times),
             'pair_outcomes': {room: dict(stat) for room, stat in counters.items()}}
    return rows, known, tape.hexdigest()


def fit(training):
    n = len(training)
    need(n > 1, 'adequate origin-only training pairs')
    x, y = (sum(item[k] for item in training) / n for k in (1, 2))
    xx = sum((u-x)**2 for _, u, _ in training)
    xy = sum((u-x)*(v-y) for _, u, v in training)
    a = min(Q(1), max(Q(0), xy/xx)) if xx else Q(0)
    return {'constant_drift_K': y, 'gradient_coefficient': a, 'gradient_intercept_K': y-a*x}


def errors(card, test):
    metrics = {}
    for tag, model in (('persistence', (Q(0), Q(0))),
                       ('constant_drift', (card['constant_drift_K'], Q(0))),
                       ('gradient', (card['gradient_intercept_K'], card['gradient_coefficient']))):
        b, a = model
        residuals = [abs(b+a*x-y) for _, x, y in test]
        metrics[tag] = {'MAE_K': sum(residuals)/len(test), 'maximum_K': max(residuals),
                        'beats_persistence': sum(e < abs(row[2]) for e, row in zip(residuals, test, strict=True))}
    return metrics


def study(p, pin, by_room, counts, tape):
    rooms = {}
    for name, streams in by_room.items():
        training, test = streams['train'], streams['test']
        need(test, 'nonempty eligible holdout')
        card = fit(training)
        months = defaultdict(list)
        for row in test:
            months[row[0]].append(row)
        rooms[name] = {'fit': card, 'test_scores': errors(card, test),
                       'monthly': {m: {'pairs': len(rows), 'scores': errors(card, rows)}
                                   for m, rows in months.items()}}
    primary = all(x['test_scores']['gradient']['MAE_K'] < x['test_scores'][b]['MAE_K']
                  for x in rooms.values() for b in ('constant_drift', 'persistence'))
    return {'status': 'PASS', 'version': p['version'], 'freeze_sha256': pin,
            'counts': counts, 'admission_tape_sha256': tape, 'rooms': rooms,
            'gradient_beats_both_baselines_in_both_rooms': primary}


def main():
    from independent import audit

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True)
    args = parser.parse_args()
    frozen, pin = HERE / 'freeze.json', args.freeze_sha256
    need(digest(frozen) == pin, 'externally pinned design')
    freeze, p, receipt = [json.loads((HERE/name).read_bytes()) for name in
                          ('freeze.json', 'protocol.json', 'acquisition.json')]
    need(freeze['version'] == p['version'] and freeze['before_first_calculation'], 'registered version')
    for name, sha in freeze['files_sha256'].items():
        need(digest(HERE/name) == sha, f'unchanged source {name}')
    bodies, fields = sources(p, receipt)
    capture, out = args.mode == 'capture', HERE/'results'

    def retain(name, value):
        path = out/f'{name}.json'
        if capture:
            with path.open('xb') as stream:
                stream.write(encoded(value))
        else:
            need(path.read_bytes() == encoded(value), f'exact replay {name}')

    if capture:
        out.mkdir()
        retain('first-attempt', {'freeze_sha256': pin, 'exclusive': True})
    result = study(p, pin, *cohort(p, {k: table(path, fields[k]) for k, path in bodies.items()}))
    retain('study', result)
    retain('audit', audit(p, result, bodies, fields))
    print(json.dumps({'status': 'PASS', 'counts': result['counts'],
                      'scientific_sha256': {key: digest(out/f'{key}.json') for key in ('study', 'audit')}}))


if __name__ == '__main__':
    main()
