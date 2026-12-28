"""Exact tables and outward decimal displays of the frozen reported-table study."""
import argparse
import csv
from fractions import Fraction as F
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER / 'successors/reported-heatpump-v1'
OUT = OWNER / 'docs/results/2026/11-19'
sys.path.insert(0, str(STAGE))
import record
FREEZE = '30d11943638ff990b7aa6ad3dd6d1690eb14b0bc5adb00c94e1e78aaecf21233'
STUDY = '635c921ac3de4ff394237aaa2b7c5beca5d5476ec09bd9f02694935d888d9e69'
AUDIT = '549b7a96ad5cb837fbca083d291815c1a3a7a09df97453a7a508f41bb0ce1323'


def display(value):
    value = F(value); scale = 10**6
    def shown(n):
        return ('-' if n < 0 else '')+str(abs(n)//scale)+'.'+str(abs(n)%scale).zfill(6)
    return [shown((value*scale).__floor__()), shown((value*scale).__ceil__())]


def analyze():
    record.checked(FREEZE)
    assert record.sha(STAGE / 'results/study.json') == STUDY and record.sha(STAGE / 'results/audit.json') == AUDIT
    report = record.load(STAGE / 'results/study.json'); audit = record.load(STAGE / 'results/audit.json')
    assert audit['status'] == 'PASS' and audit['study_sha256'] == STUDY and audit['summary'] == report['summary']
    monthly, groups, boundaries, shown = [], [], [], []
    for c in report['monthly']:
        box = c['ratio_printing_box'] or ['', '']
        monthly.append({k: c[k] if c[k] is not None else '' for k in ['id', 'year', 'month', 'mode', 'status', 'Q_kWh', 'E_kWh', 'R_kWh', 'source_COP', 'ratio', 'rounding_overlap', 'source_gap_tag']}
                       | {'ratio_printing_lo_exact': box[0], 'ratio_printing_hi_exact': box[1]})
        if c['mode'] == 'heat':
            boundaries.append({'id': c['id'], 'scope': 'MONTH', 'Q_kWh': c['Q_kWh'], 'E_kWh': c['E_kWh'], 'R_kWh': c['R_kWh'],
                               **{k: v if v is not None else '' for k, v in c['resistance_diagnostic'].items()}})
    for g in report['groups']:
        keys = ['id', 'year', 'mode', 'positive_input_months', 'positive_output_input_months', 'Q_kWh', 'E_kWh', 'R_kWh',
                'pooled_ratio', 'electricity_weighted_ratio', 'weighted_identity', 'unweighted_positive_input_ratio',
                'unweighted_positive_output_input_ratio', 'naive_all12_printed_COP_mean', 'unweighted_minus_pooled',
                'unweighted_relative_difference_percent', 'resistance_fraction_of_input']
        row = {k: g[k] if g[k] is not None else '' for k in keys}
        row.update(source_gap_months='|'.join(g['source_gap_months']), pooled_printing_lo_exact=g['pooled_printing_box'][0],
                   pooled_printing_hi_exact=g['pooled_printing_box'][1])
        show = {'id': g['id'], 'positive_input_months': g['positive_input_months']}
        for key in ['pooled_ratio', 'unweighted_positive_input_ratio', 'unweighted_relative_difference_percent', 'naive_all12_printed_COP_mean']:
            lo, hi = display(g[key]); row[key+'_lo_outward'] = lo; row[key+'_hi_outward'] = hi
            show[key+'_exact'] = g[key]; show[key+'_display'] = [lo, hi]
        if g['resistance_diagnostic']:
            boundaries.append({'id': g['id'], 'scope': 'POOLED', 'Q_kWh': g['Q_kWh'], 'E_kWh': g['E_kWh'], 'R_kWh': g['R_kWh'], **g['resistance_diagnostic']})
            show['resistance'] = {k: {'exact': v, 'display': display(v)} for k, v in g['resistance_diagnostic'].items() if k != 'status'}
            show['resistance_fraction_exact'] = g['resistance_fraction_of_input']; show['resistance_fraction_display'] = display(g['resistance_fraction_of_input'])
        groups.append(row); shown.append(show)
    tables = {'nist-hvac-source-cells.csv': report['source_cells'], 'nist-hvac-monthly.csv': monthly,
              'nist-hvac-groups.csv': groups, 'nist-hvac-resistance.csv': boundaries}
    raw = {}
    for name, rows in tables.items():
        stream = io.StringIO(newline=''); writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows); raw[name] = stream.getvalue().encode()
    result = {'status': 'PASS', 'version': record.VERSION, 'freeze_sha256': FREEZE, 'study_sha256': STUDY, 'audit_sha256': AUDIT,
              'summary': report['summary'], 'groups': shown, 'CSV_rows': {k: len(v) for k, v in tables.items()},
              'CSV_sha256': {k: hashlib.sha256(v).hexdigest() for k, v in raw.items()}, 'limits': report['limits'],
              'new_measurements': 0, 'independent_source_review': 'PENDING', 'hourly_data_acquired': False, 'physical_validation': False}
    return result, tables, raw


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--check', action='store_true'); args = parser.parse_args()
    result, tables, raw = analyze()
    for name, data in raw.items():
        if args.check:
            assert (OUT / name).read_bytes() == data
        else:
            with (OUT / name).open('xb') as stream:
                stream.write(data)
    target = OUT / 'nist-hvac-analysis.json'
    if args.check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print({'status': 'PASS', 'CSV_rows': result['CSV_rows'], 'groups': result['groups']})
