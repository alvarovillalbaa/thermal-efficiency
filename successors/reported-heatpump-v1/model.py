"""Reported-table accounting, not an equipment model."""
import csv
from fractions import Fraction as F
import io
import re


def parse(text, protocol):
    rows = list(csv.reader(io.StringIO(text), delimiter='\t'))
    if not rows or rows[0] != ['metric', 'year']+protocol['months']:
        raise ValueError('source header/order')
    values, cells = {}, []
    expected = {(m, y) for m in protocol['metrics'] for y in protocol['years']}
    for line, row in enumerate(rows[1:], 2):
        if len(row) != 14 or tuple(row[:2]) not in expected or tuple(row[:2]) in values:
            raise ValueError('source row identity/completeness')
        metric, year = row[:2]; digits = 2 if metric.startswith('COP_') else 1
        if not all(re.fullmatch(r'(0|[1-9][0-9]*)\.[0-9]{'+str(digits)+'}', x) for x in row[2:]):
            raise ValueError('nonnegative fixed decimal required')
        values[(metric, year)] = dict(zip(protocol['months'], map(F, row[2:]), strict=True))
        for col, (month, lexeme) in enumerate(zip(protocol['months'], row[2:], strict=True), 3):
            cells.append({'metric': metric, 'year': year, 'month': month, 'lexeme': lexeme,
                          'table': 'Table6', 'tsv_line': line, 'tsv_column': col})
    if set(values) != expected:
        raise ValueError('missing source row')
    return values, cells


def box(value, half):
    return [max(F(0), value-half), value+half]


def ratio_box(q, e):
    if e[0] <= 0:
        raise ValueError('nonpositive denominator bound')
    return [q[0]/e[1], q[1]/e[0]]


def mean(values):
    return sum(values, F(0))/len(values) if values else None


def strings(values):
    return [str(v) for v in values]


def boundary(q, e, r):
    if not 0 <= r <= e or r > q:
        raise ValueError('resistance subledger inconsistent')
    if e == r:
        return {'status': 'UNDEFINED_ZERO_REMAINING_INPUT', 'asymmetric_Q_over_E_minus_R': None,
                'unity_bookkeeping_Q_minus_R_over_E_minus_R': None}
    return {'status': 'DEFINED_ACCOUNTING_DIAGNOSTIC', 'asymmetric_Q_over_E_minus_R': str(q/(e-r)),
            'unity_bookkeeping_Q_minus_R_over_E_minus_R': str((q-r)/(e-r))}


def card(year, month, mode, q, e, r, c, gap):
    if q < 0 or e < 0 or c < 0 or e == 0 and q != 0:
        raise ValueError('invalid nominal energy')
    rb = ratio_box(box(q, F(1, 20)), box(e, F(1, 20))) if e else None
    cb = box(c, F(1, 200))
    overlap = max(rb[0], cb[0]) <= min(rb[1], cb[1]) if rb else None
    return {'id': year+':'+month+':'+mode, 'year': year, 'month': month, 'mode': mode,
            'Q_kWh': str(q), 'E_kWh': str(e), 'R_kWh': str(r) if r is not None else None,
            'source_COP': str(c), 'ratio': str(q/e) if e else None,
            'status': 'POSITIVE_OUTPUT_INPUT' if q else 'ZERO_OUTPUT_POSITIVE_INPUT' if e else 'UNDEFINED_ZERO_INPUT',
            'ratio_printing_box': strings(rb) if rb else None, 'source_COP_printing_box': strings(cb),
            'rounding_overlap': overlap, 'source_gap_tag': gap,
            'resistance_diagnostic': boundary(q, e, r) if mode == 'heat' else None}


def group(year, mode, cards):
    q = sum((F(c['Q_kWh']) for c in cards), F(0)); e = sum((F(c['E_kWh']) for c in cards), F(0))
    active = [c for c in cards if F(c['E_kWh']) > 0]
    useful = [c for c in active if F(c['Q_kWh']) > 0]
    pooled = q/e; average = mean([F(c['ratio']) for c in active])
    weighted = sum((F(c['E_kWh'])*F(c['ratio']) for c in active), F(0))/e
    bounds = [sum((box(F(c['Q_kWh']), F(1, 20))[i] for c in cards), F(0)) for i in [0, 1]]
    ebounds = [sum((box(F(c['E_kWh']), F(1, 20))[i] for c in cards), F(0)) for i in [0, 1]]
    r = sum((F(c['R_kWh']) for c in cards), F(0)) if mode == 'heat' else None
    return {'id': year+':'+mode, 'year': year, 'mode': mode, 'months': [c['month'] for c in cards],
            'positive_input_months': len(active), 'positive_output_input_months': len(useful),
            'Q_kWh': str(q), 'E_kWh': str(e), 'R_kWh': str(r) if r is not None else None,
            'pooled_ratio': str(pooled), 'pooled_printing_box': strings(ratio_box(bounds, ebounds)),
            'electricity_weighted_ratio': str(weighted), 'weighted_identity': weighted == pooled,
            'unweighted_positive_input_ratio': str(average),
            'unweighted_positive_output_input_ratio': str(mean([F(c['ratio']) for c in useful])),
            'naive_all12_printed_COP_mean': str(mean([F(c['source_COP']) for c in cards])),
            'unweighted_minus_pooled': str(average-pooled), 'unweighted_relative_difference_percent': str(100*(average/pooled-1)),
            'source_gap_months': [c['month'] for c in cards if c['source_gap_tag']],
            'resistance_fraction_of_input': str(r/e) if r is not None else None,
            'resistance_diagnostic': boundary(q, e, r) if r is not None else None}


def build(protocol, text):
    values, cells = parse(text, protocol); cards, groups = [], []
    for year in protocol['years']:
        for mode in protocol['modes']:
            subset = []
            for month in protocol['months']:
                q, e, c = [values[(prefix+mode+suffix, year)][month] for prefix, suffix in [('Q_', '_kWh'), ('E_', '_kWh'), ('COP_', '')]]
                r = values[('R_heat_kWh', year)][month] if mode == 'heat' else None
                subset.append(card(year, month, mode, q, e, r, c, protocol['gap_tags'].get(year+':'+month)))
            cards += subset; groups.append(group(year, mode, subset))
    return {'version': protocol['version'], 'limits': protocol['limits'], 'source_cells': cells, 'monthly': cards, 'groups': groups,
            'summary': {'source_cells': len(cells), 'source_facility_months': 24, 'monthly_mode_cards': len(cards),
                        'groups': len(groups), 'positive_input_cards': sum(c['ratio'] is not None for c in cards),
                        'undefined_zero_input_cards': sum(c['ratio'] is None for c in cards),
                        'zero_output_positive_input_cards': sum(c['status'] == 'ZERO_OUTPUT_POSITIVE_INPUT' for c in cards),
                        'rounding_compatible_cards': sum(c['rounding_overlap'] is True for c in cards),
                        'rounding_incompatible_cards': sum(c['rounding_overlap'] is False for c in cards),
                        'heating_boundary_cards': 24, 'new_measurements': 0}}
