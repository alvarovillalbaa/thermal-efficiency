"""Exact tables for two distinct initialization quantifiers."""
import argparse
from collections import Counter
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/terminal-inventory-v1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
import record

PINS = {'freeze.json': 'd6ebd766bb3a72aaed7998a82df8c30ea90101f6ce43314722196de3dbb78d71',
        'results/study.json': 'aa4c12080bb0ca9d75c9c39d16ca55991bbd6e9279297b72d723b4f9ef3cf875',
        'results/audit.json': '62a0f70534b1074e5e4ab5352b828662fa6d16f8e7f8203876286aa989bd57a8'}


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def out6(pair):
    lo, hi = map(Q, pair)
    scale = 10**6
    ends = [lo.numerator*scale//lo.denominator, -((-hi.numerator*scale)//hi.denominator)]
    return [('−' if n < 0 else '')+str(abs(n)//scale)+'.'+str(abs(n)%scale).zfill(6) for n in ends]


def flatten(row):
    out = {}
    for key, value in row.items():
        if isinstance(value, list):
            assert len(value) == 2
            out[key+'_lo'], out[key+'_hi'] = value
        else:
            out[key] = value
    return out


def analyze():
    record.checked(PINS['freeze.json'])
    assert all(record.sha(STAGE/n) == h for n, h in PINS.items())
    study = record.load(STAGE/'results/study.json')
    cases = [flatten(row) for row in study['cases']]
    paths = [flatten({'source_case_id': name, **row}) for name, row in study['paths'].items()]
    summaries = []
    for amplitude in ['0', '1', '3', '5']:
        for width in ['0', '1/10', '1/4']:
            roles = [r for r in study['cases'] if r['amplitude_K'] == amplitude and r['initial_half_width_K'] == width]
            row = {'amplitude_K': amplitude, 'initial_half_width_K': width, 'roles': len(roles)}
            for field, values in [('independent_rectangle_terminal_sign', ['ALL_NEGATIVE', 'ALL_POSITIVE', 'BOTH_SIGNS', 'BOUNDARY_UNRESOLVED']),
                                  ('closing_initial_band_support', ['ALL_PHASE_INITIALS_IN_BAND', 'NO_PHASE_INITIAL_IN_BAND', 'SOME_PHASES_ONLY', 'BOUNDARY_UNRESOLVED']),
                                  ('closing_family_comfort', ['CERTIFIED_ALL_PHASES', 'VIOLATION_WITNESS', 'BOUNDARY_UNRESOLVED'])]:
                counts = Counter(r[field] for r in roles)
                row.update({field+'__'+v: counts[v] for v in values})
            row['joint_all_phase_family_certified'] = sum(r['joint_all_phase_family_certified'] for r in roles)
            summaries.append(row)
    tables = {'terminal-inventory-cases.csv': cases, 'terminal-inventory-schedules.csv': paths,
              'terminal-inventory-summaries.csv': summaries}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    first = study['cases'][0]
    example = {'selection': 'first source-ordered role;zero weather amplitude and exact20degC parent initialization',
               'case_id': first['case_id'],
               'stored_heat_change_min_kWh_out6': out6(first['stored_heat_change_min_kWh']),
               'required_closing_initial_temperature_c_out6': out6([str(Q(v)+20) for v in first['closing_initial_offset_min_K']]),
               'band_support': first['closing_initial_band_support'], 'family_comfort': first['closing_family_comfort']}
    result = {'status': 'PASS', 'version': record.VERSION, 'pins': PINS, 'counts': study['counts'],
              'summaries': summaries, 'worked_example': example,
              'joint_certificates_also_parent_comfort_certified': sum(r['joint_all_phase_family_certified'] and r['parent_comfort_status'] == 'CERTIFIED_ALL_PHASES' for r in study['cases']),
              'CSV': {n: {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b), 'rows': len(tables[n]),
                          'cells': sum(len(row) for row in tables[n])} for n, b in payloads.items()},
              'initialization_quantifiers': 'Parent independent rectangle retained;new closing family ties initial state to unknown fixed phase. No probability or controller implementation.',
              'physical_validation': False, 'electrical_savings': False, 'downstream_admission': False,
              'recovered_laptop_data_inspected_or_merged': False}
    return result, payloads


def main():
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result, payloads = analyze()
    payloads['terminal-inventory-analysis.json'] = record.encoded(result)
    for name, raw in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print(record.encoded({'status': 'PASS', 'counts': result['counts'], 'CSV': result['CSV'], 'example': result['worked_example']}).decode(), end='')


if __name__ == '__main__':
    main()
