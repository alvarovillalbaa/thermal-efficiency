"""Exact source-body, hourly-cell and literature-table intake; never calibrates."""
import csv
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
MISSING = {'', 'NA', 'NaN', 'nan'}
NUMBER = re.compile(r'[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?\Z')


def encode(obj):
    return (json.dumps(obj, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def number(value):
    if value in MISSING:
        return None
    if not NUMBER.fullmatch(value) or len(value) > 80:
        raise ValueError('unregistered number:'+repr(value))
    return Fraction(value)


def rows(path, delimiter=','):
    values = list(csv.reader(io.StringIO(path.read_text(), newline=''), delimiter=delimiter))
    if not values or len(set(values[0])) != len(values[0]) or any(len(r) != len(values[0]) for r in values[1:]):
        raise ValueError('CSV shape/header')
    return values[0], values[1:]


def hashes(path):
    header, body = rows(path)
    assert header == ['#file', 'bytes', 'md5hash', 'sha256hash']
    result = {r[0].strip(): dict(zip(header[1:], r[1:])) for r in body}
    assert len(result) == len(body)
    return result


def body_checks():
    plan = load(HERE/'requests.json')
    captures = load(HERE/'curl-acquisition.json')['records']
    assert [r['request'] for r in captures] == plan['requests']
    indexes = {label: hashes(HERE/'raw'/('hashes-'+label+'.csv')) for label in ['pinned', 'current']}
    result = []
    for r in captures:
        p = HERE/'raw'/r['request']['path']
        b = p.read_bytes()
        s, m = hashlib.sha256(b).hexdigest(), hashlib.md5(b, usedforsecurity=False).hexdigest()
        assert r['returncode'] == 0 and r['HTTP_status_chain'] == [200]
        assert len(b) <= r['request']['maximum_bytes']
        h = r['selected_HTTP_headers']
        assert 'content-length' not in h or len(b) == int(h['content-length'])
        answer = {'id': r['request']['id'], 'path': str(p.relative_to(HERE)), 'URL': r['request']['url'],
            'bytes': len(b), 'sha256': s, 'md5': m,
            'S3_SHA256_match': s == h['x-amz-meta-sha256sum'] if 'x-amz-meta-sha256sum' in h else None,
            'S3_MD5_match': m == h['x-amz-meta-md5sum'] if 'x-amz-meta-md5sum' in h else None,
            'ETag_MD5_match': m == h['etag'].strip('"') if 'x-amz-meta-md5sum' in h else None}
        for label, index in indexes.items():
            expected = index.get(r['request']['url'])
            answer[label+'_index'] = expected
            answer[label+'_index_match'] = (len(b) == int(expected['bytes']) and s == expected['sha256hash'] and m == expected['md5hash']) if expected else None
        result.append(answer)
    pinned = (HERE/'raw/hashes-pinned.csv').read_bytes()
    assert hashlib.sha1(b'blob '+str(len(pinned)).encode()+b'\0'+pinned).hexdigest() == '6bc3e9cda1321a0671d6d0418c5328d242cd0280'
    assert sum(r['bytes'] for r in result) <= plan['maximum_total_body_bytes']
    return result, {k: len(v) for k, v in indexes.items()}


def hourly(path):
    header, data = rows(path)
    assert header[0] == 'Timestamp' and len(header) == 11
    stats = {n: {'known': 0, 'missing': {}, 'negative': 0, 'zero': 0, 'minimum': None, 'maximum': None} for n in header[1:]}
    tape = hashlib.sha256()
    times, months, nonhour = set(), {}, []
    last = None
    for i, r in enumerate(data):
        at = datetime.fromisoformat(r[0])
        if at.utcoffset() is None:
            raise ValueError('naive timestamp')
        utc = at.astimezone(timezone.utc)
        times.add(utc)
        if last is not None and utc-last != __import__('datetime').timedelta(hours=1):
            nonhour.append({'row': i, 'elapsed_seconds': int((utc-last).total_seconds())})
        last = utc
        month = at.strftime('%Y-%m')
        months.setdefault(month, dict.fromkeys(header[1:], 0))
        for n, token in zip(header[1:], r[1:], strict=True):
            value, s = number(token), stats[n]
            if value is None:
                s['missing'][token] = s['missing'].get(token, 0)+1
            else:
                s['known'] += 1
                months[month][n] += 1
                s['negative'] += value < 0
                s['zero'] += value == 0
                s['minimum'] = min(value, s['minimum']) if s['minimum'] is not None else value
                s['maximum'] = max(value, s['maximum']) if s['maximum'] is not None else value
            tape.update(encode([i, r[0], n, token, str(value) if value is not None else None]))
    for s in stats.values():
        for k in ['minimum', 'maximum']:
            s[k] = str(s[k]) if s[k] is not None else None
        assert s['known']+sum(s['missing'].values()) == len(data)
    return {'rows': len(data), 'numeric_slots': len(data)*(len(header)-1), 'header': header,
        'first_timestamp': data[0][0], 'last_timestamp': data[-1][0], 'duplicate_UTC_timestamps': len(data)-len(times),
        'non_hour_steps': nonhour, 'channels': stats, 'monthly_known_cells': months, 'all_cell_tape_sha256': tape.hexdigest()}


def dictionary():
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    with zipfile.ZipFile(HERE/'raw/dictionary.docx') as z:
        root = ET.fromstring(z.read('word/document.xml'))
    found = {}
    for tr in root.findall('.//'+ns+'tr'):
        values = [' '.join(''.join(t.itertext()) for t in c.findall('.//'+ns+'p')).strip() for c in tr.findall(ns+'tc')]
        if values and values[0].startswith('HVAC_'):
            assert len(values) == 6 and values[0] not in found
            found[values[0]] = values
    assert len(found) == 10
    return found


def units_and_coverage(hourlies):
    doc = dictionary()
    cards = []
    for year, data in hourlies.items():
        head, body = rows(HERE/'raw'/('metadata-'+year.lower()+'.csv'))
        metadata = {r[0]: dict(zip(head[1:], r[1:])) for r in body}
        assert len(metadata) == len(body)
        for n in data['header'][1:]:
            m = metadata[n]
            unit = m['Units']
            dunit = doc[n][-1]
            canonical = unit.replace('degrees ', '°')
            cards.append({'year': year, 'channel': n, 'metadata_unit': unit, 'dictionary_unit': dunit,
                'unit_labels_agree': canonical == dunit, 'aggregation': m['Aggregation_Method'],
                'description': m['Description'], 'metadata_min': m['min_value'], 'metadata_max': m['max_value']})
    return cards


def pdf_tables():
    pages = {n: subprocess.check_output(['pdftotext', '-f', str(n), '-l', str(n), '-layout', str(HERE/'raw/article.pdf'), '-']).decode() for n in [17, 20]}
    t3head, t3body = rows(OWNER/'successors/nist-boundary-parity-v1/table3-rows.tsv', '\t')
    labels = {'Q_heat_kWh': 'Heating Load', 'Q_cool_kWh': 'Cooling Load', 'E_heat_kWh': 'Heat Pump Heating',
        'E_cool_kWh': 'Heat Pump Cooling', 'E_WHD_kWh': 'Whole House Dehumidifier', 'E_HRV_kWh': 'Heat Recovery Ventilator'}
    checks = []
    for r in t3body:
        label = labels[r[0]]+' – Yr. '+r[1][1:]
        line = next(l.strip() for l in pages[17].splitlines() if l.strip().startswith(label))
        tokens = line[len(label):].split()
        assert tokens == r[2:] and len(tokens) == 13
        checks += [{'table': 3, 'year': r[1], 'metric': r[0], 'month': m, 'token': token} for m, token in zip(t3head[2:], tokens, strict=True)]
    header, body = rows(OWNER/'successors/reported-heatpump-v1/table6-pdf.csv')
    labels6 = {'Q_heat_kWh': ('Heating Mode', 0), 'E_heat_kWh': ('Heating Mode', 1), 'R_heat_kWh': ('Resistive Heat', 0),
        'COP_heat': ('Heating Mode', 2), 'Q_cool_kWh': ('Cooling Mode', 0), 'E_cool_kWh': ('Cooling Mode', 1), 'COP_cool': ('Cooling Mode', 2)}
    for metric, (label, index) in labels6.items():
        for year in ['Y1', 'Y2']:
            pattern = re.compile(r'^'+re.escape(label)+r'\s+Yr\.\s*'+year[1:]+r'\s+(.*)$')
            lines = [m.group(1) for l in pages[20].splitlines() if (m := pattern.fullmatch(l.strip()))]
            tokens = lines[index].split()
            expected = [dict(zip(header, r)) for r in body if r[0] == year]
            assert len(tokens) == len(expected) == 12
            for token, old in zip(tokens, expected, strict=True):
                assert token == old[metric]
                checks.append({'table': 6, 'year': year, 'metric': metric, 'month': old['month'], 'token': token})
    assert len(checks) == 311
    return {'cells': checks, 'Poppler_text_sha256': {str(n): hashlib.sha256(v.encode()).hexdigest() for n, v in pages.items()},
        'critical_November_tokens': ['830.4', '832.1'], 'discrepancy_resolved': False,
        'visual_review': 'Same assessor inspected complete rendered pages17/20; critical values and dated footnotes agree. Independent human review remains pending.'}


def analyze():
    sources, index_counts = body_checks()
    data = {year: hourly(HERE/'raw'/('hvac-'+year.lower()+'.csv')) for year in ['Y1', 'Y2']}
    return {'status': 'PASS', 'version': 'en04/nist-source-body/1.0.0', 'protocol_sha256': sha(HERE/'protocol.json'),
        'sources': sources, 'index_entry_counts': index_counts, 'hourly': data, 'unit_cards': units_and_coverage(data),
        'PDF_table_readback': pdf_tables(), 'empirical_identification_admission': 'HOLD',
        'physical_validation': False, 'native_calibration': False, 'new_measurements': 0,
        'energy_or_COP_computed': False, 'missing_values_imputed': False, 'unit_conversion_applied': False,
        'hold_reasons': ['Year2 HVAC and metadata bodies disagree with current index and advertised S3 SHA256/MD5; matching ETags retained separately.',
            'Dehumidifier temperature unit labels conflict between dictionary and metadata; no silent interpretation.',
            'Per-hour valid-minute counts, quality flags, calibration and heat-pump airflow/thermal-output numerator are absent from these selected HVAC CSVs.',
            'November cross-table discrepancy and reversed missing-day prose remain unresolved.']}


if __name__ == '__main__':
    report = analyze()
    target = HERE/'results/inventory.json'
    if '--check' in sys.argv:
        assert target.read_bytes() == encode(report)
    else:
        target.parent.mkdir()
        with target.open('xb') as f:
            f.write(encode(report))
    print(json.dumps({'status': 'PASS', 'sha256': sha(target), 'source_bodies': len(report['sources']),
        'rows': sum(x['rows'] for x in report['hourly'].values()), 'admission': report['empirical_identification_admission']}))
