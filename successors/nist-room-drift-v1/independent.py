"""Reparse original readings and certify fits and matched errors."""

from collections import defaultdict
import csv
from datetime import datetime, timezone
from decimal import Decimal
from fractions import Fraction as Q

from run import cohort, need


def parse(path, fields):
    result = {}
    previous = None
    with path.open(newline='', encoding='utf-8-sig') as stream:
        reader = csv.reader(stream)
        columns = next(reader)
        timestamp = columns.index('Timestamp')
        numerics = [columns.index(name) for name in fields]
        for index, row in enumerate(reader):
            label = row[timestamp]
            at = datetime.strptime(label.replace('T', ' '), '%Y-%m-%d %H:%M:%S%z').astimezone(timezone.utc)
            need(previous is None or previous < at, 'independent time order')
            values = []
            for j in numerics:
                token = row[j].strip()
                value = None if token.lower() in ('', 'na') else Decimal(token)
                values.append(Q(value) if value is not None and value.is_finite() else None)
            result[at] = (index, label, values)
            previous = at
    return result


def certify(cards, training):
    a, b, drift = (cards[key] for key in ('gradient_coefficient', 'gradient_intercept_K', 'constant_drift_K'))
    n = len(training)
    x, y, xx, xy = [sum((f(u, v) for _, u, v in training), Q(0))
                    for f in (lambda u,v: u, lambda u,v: v, lambda u,v: u*u, lambda u,v: u*v)]
    need(0 <= a <= 1 and n*drift == y and n*b + a*x == y, 'exact intercept normal equations')
    slope_gradient = a*xx + b*x - xy
    need((a == 0 and slope_gradient >= 0) or (a == 1 and slope_gradient <= 0) or
         (0 < a < 1 and slope_gradient == 0), 'optimal constrained gradient coefficient')
    if n*xx == x*x:
        need(a == 0, 'registered constant-gradient tie break')


def certify_scores(report, card, pairs):
    expected = {'persistence': [], 'constant_drift': [], 'gradient': []}
    hits = dict.fromkeys(expected, 0)
    for _, gradient, observed in pairs:
        baseline = abs(observed)
        values = (baseline, abs(observed-card['constant_drift_K']),
                  abs(observed-card['gradient_intercept_K']-gradient*card['gradient_coefficient']))
        for name, value in zip(expected, values, strict=True):
            expected[name].append(value)
            hits[name] += value < baseline
    need(report.keys() == expected.keys(), 'same forecast arms')
    for name, errors in expected.items():
        metric = report[name]
        need(metric['MAE_K']*len(pairs) == sum(errors) and metric['maximum_K'] == max(errors) and
             metric['beats_persistence'] == hits[name], 'exact held-out errors')


def audit(p, study, bodies, fields):
    original = {role: parse(path, fields[role]) for role, path in bodies.items()}
    rows, counts, digest = cohort(p, original)
    need(counts == study['counts'] and study['admission_tape_sha256'] == digest,
         'independent numeric and timestamp parsing')
    need(sum(len(t) for t in original.values()) >= 3*counts['joined_hours'], 'literal source row accounting')
    total = tested = 0
    improvements = []
    for room, groups in rows.items():
        train, test = groups['train'], groups['test']
        report = study['rooms'][room]
        need(all(m < '2014-01' for m, _, _ in train) and all(m >= '2014-01' for m, _, _ in test),
             'disjoint origin periods')
        card = report['fit']
        certify(card, train)
        total += len(train)
        tested += len(test)
        certify_scores(report['test_scores'], card, test)
        per_month = defaultdict(list)
        for row in test:
            per_month[row[0]].append(row)
        need(per_month.keys() == report['monthly'].keys(), 'complete month coverage')
        for month, pairs in per_month.items():
            weights = report['monthly'][month]
            need(weights['pairs'] == len(pairs), 'literal month denominator')
            certify_scores(weights['scores'], card, pairs)
        scores = report['test_scores']
        improvements.append(scores['gradient']['MAE_K'] < min(scores[k]['MAE_K']
                                                             for k in ('persistence', 'constant_drift')))
    need(all(improvements) == study['gradient_beats_both_baselines_in_both_rooms'], 'primary comparison')
    return {'status': 'PASS', 'freeze_sha256': study['freeze_sha256'], 'counts': counts,
            'selected_slots_reopened': sum(len(fields[key])*len(t) for key, t in original.items()),
            'training_pairs_checked': total, 'paired_holdout_scores': tested*3}
