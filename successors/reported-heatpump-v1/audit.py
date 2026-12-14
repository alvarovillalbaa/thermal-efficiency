"""Separate CSV parser and integer reconstruction; no primary model imports."""
import argparse
import csv
from fractions import Fraction as Q
import io
import re
import record


def reconstruct(protocol, text):
    names = ['Q_heat_kWh', 'E_heat_kWh', 'R_heat_kWh', 'COP_heat', 'Q_cool_kWh', 'E_cool_kWh', 'COP_cool']
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != ['year', 'month']+names:
        raise ValueError('PDF transcription header')
    indexed = {}; lexemes = {}
    for row in reader:
        key = row['year'], row['month']
        if set(row) != set(reader.fieldnames) or key in indexed or key[0] not in protocol['years'] or key[1] not in protocol['months']:
            raise ValueError('PDF transcription identity')
        numbers = {}
        for name in names:
            digits = 2 if name.startswith('COP_') else 1; value = row[name]
            if not re.fullmatch(r'(0|[1-9][0-9]*)\.[0-9]{'+str(digits)+'}', value):
                raise ValueError('PDF integer lexeme')
            numbers[name] = int(value.replace('.', '')); lexemes[(name, *key)] = value
        indexed[key] = numbers
    if set(indexed) != {(y, m) for y in protocol['years'] for m in protocol['months']}:
        raise ValueError('PDF source month completeness')
    return indexed, lexemes


def bnd(q, e, r):
    if not 0 <= r <= min(q, e):
        raise ValueError('resistance integer ledger')
    return {'status': 'DEFINED_ACCOUNTING_DIAGNOSTIC' if e > r else 'UNDEFINED_ZERO_REMAINING_INPUT',
            'asymmetric_Q_over_E_minus_R': str(Q(q, e-r)) if e > r else None,
            'unity_bookkeeping_Q_minus_R_over_E_minus_R': str(Q(q-r, e-r)) if e > r else None}


def verify(report, freeze, study_pin):
    protocol = record.checked(freeze)
    values, lexemes = reconstruct(protocol, (record.STAGE / 'table6-pdf.csv').read_text())
    cells = []
    for i, metric in enumerate(protocol['metrics']):
        for j, year in enumerate(protocol['years']):
            for k, month in enumerate(protocol['months']):
                cells.append({'metric': metric, 'year': year, 'month': month, 'lexeme': lexemes[(metric, year, month)],
                              'table': 'Table6', 'tsv_line': 2+2*i+j, 'tsv_column': 3+k})
    monthly, groups = [], []
    for year in protocol['years']:
        for mode in protocol['modes']:
            qs, es, rs, cs, ratios, positive_ratios, gapmonths = [], [], [], [], [], [], []
            for month in protocol['months']:
                row = values[(year, month)]
                q, e, c = (row[x] for x in ['Q_'+mode+'_kWh', 'E_'+mode+'_kWh', 'COP_'+mode])
                r = row['R_heat_kWh'] if mode == 'heat' else None
                if e == 0 and q:
                    raise ValueError('positive thermal output without nominal input')
                # Integer half-units: energy lower/upper are (2*n +/-1)/20.
                qb = [max(0, 2*q-1), 2*q+1]; eb = [max(0, 2*e-1), 2*e+1]
                rb = [Q(qb[0], eb[1]), Q(qb[1], eb[0])] if e else None
                cb = [Q(max(0, 2*c-1), 200), Q(2*c+1, 200)]
                overlap = max(rb[0], cb[0]) <= min(rb[1], cb[1]) if e else None
                gap = protocol['gap_tags'].get(year+':'+month)
                monthly.append({'id': year+':'+month+':'+mode, 'year': year, 'month': month, 'mode': mode,
                    'Q_kWh': str(Q(q, 10)), 'E_kWh': str(Q(e, 10)), 'R_kWh': str(Q(r, 10)) if r is not None else None,
                    'source_COP': str(Q(c, 100)), 'ratio': str(Q(q, e)) if e else None,
                    'status': 'POSITIVE_OUTPUT_INPUT' if q else 'ZERO_OUTPUT_POSITIVE_INPUT' if e else 'UNDEFINED_ZERO_INPUT',
                    'ratio_printing_box': list(map(str, rb)) if rb else None, 'source_COP_printing_box': list(map(str, cb)),
                    'rounding_overlap': overlap, 'source_gap_tag': gap, 'resistance_diagnostic': bnd(q, e, r) if mode == 'heat' else None})
                qs.append(q); es.append(e); cs.append(c)
                if r is not None:
                    rs.append(r)
                if e:
                    ratios.append(Q(q, e))
                    if q:
                        positive_ratios.append(Q(q, e))
                if gap:
                    gapmonths.append(month)
            q, e = sum(qs), sum(es); ratio = Q(q, e); average = sum(ratios)/len(ratios)
            weighted = sum((Q(a, b)*b for a, b in zip(qs, es, strict=True) if b), Q(0))/e
            qlo, qhi = sum(max(0, 2*n-1) for n in qs), sum(2*n+1 for n in qs)
            elo, ehi = sum(max(0, 2*n-1) for n in es), sum(2*n+1 for n in es)
            groups.append({'id': year+':'+mode, 'year': year, 'mode': mode, 'months': protocol['months'],
                'positive_input_months': len(ratios), 'positive_output_input_months': len(positive_ratios),
                'Q_kWh': str(Q(q, 10)), 'E_kWh': str(Q(e, 10)), 'R_kWh': str(Q(sum(rs), 10)) if rs else None,
                'pooled_ratio': str(ratio), 'pooled_printing_box': [str(Q(qlo, ehi)), str(Q(qhi, elo))],
                'electricity_weighted_ratio': str(weighted), 'weighted_identity': weighted == ratio,
                'unweighted_positive_input_ratio': str(average), 'unweighted_positive_output_input_ratio': str(sum(positive_ratios)/len(positive_ratios)),
                'naive_all12_printed_COP_mean': str(Q(sum(cs), 1200)),
                'unweighted_minus_pooled': str(average-ratio), 'unweighted_relative_difference_percent': str(100*(average/ratio-1)),
                'source_gap_months': gapmonths, 'resistance_fraction_of_input': str(Q(sum(rs), e)) if rs else None,
                'resistance_diagnostic': bnd(q, e, sum(rs)) if rs else None})
    summary = {'source_cells': 168, 'source_facility_months': 24, 'monthly_mode_cards': 48, 'groups': 4,
        'positive_input_cards': sum(v > 0 for row in values.values() for k, v in row.items() if k.startswith('E_')),
        'undefined_zero_input_cards': sum(v == 0 for row in values.values() for k, v in row.items() if k.startswith('E_')),
        'zero_output_positive_input_cards': sum(row['Q_'+m+'_kWh'] == 0 and row['E_'+m+'_kWh'] > 0 for row in values.values() for m in protocol['modes']),
        'rounding_compatible_cards': sum(x['rounding_overlap'] is True for x in monthly),
        'rounding_incompatible_cards': sum(x['rounding_overlap'] is False for x in monthly), 'heating_boundary_cards': 24, 'new_measurements': 0}
    expected = {'version': protocol['version'], 'limits': protocol['limits'], 'source_cells': cells,
                'monthly': monthly, 'groups': groups, 'summary': summary, 'freeze_sha256': freeze}
    if report != expected:
        different = [key for key in set(expected) | set(report) if report.get(key) != expected.get(key)]
        raise ValueError('complete reported-table reconstruction mismatch: '+','.join(sorted(different)))
    return {'status': 'PASS', 'version': protocol['version'], 'freeze_sha256': freeze, 'study_sha256': study_pin,
            'summary': summary, 'lexemes_checked': len(lexemes), 'integer_reconstructed_cards': len(monthly),
            'integer_reconstructed_groups': len(groups), 'shared_source_assessors': 1, 'formal_proof_checker': False,
            'independent_human_review': 'PENDING', 'physical_validation': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('action', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--audit-sha256'); args = parser.parse_args()
    path = record.STAGE / 'results/audit.json'; study = record.STAGE / 'results/study.json'
    if record.sha(study) != args.study_sha256:
        raise ValueError('external study pin mismatch')
    if args.action == 'replay' and (not args.audit_sha256 or record.sha(path) != args.audit_sha256):
        raise ValueError('external audit pin mismatch')
    result = verify(record.load(study), args.freeze_sha256, args.study_sha256)
    if args.action == 'capture':
        record.write(path, result)
    elif path.read_bytes() != record.encoded(result):
        raise ValueError('exact independent replay mismatch')
    print({'status': 'PASS', 'audit_sha256': record.sha(path), 'summary': result['summary']})
