"""Separate Decimal/CSV source audit; does not import the primary inventory."""
import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal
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


def enc(v):
    return (json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rat(value):
    a, b = value.as_integer_ratio()
    return str(a) if b == 1 else str(a)+'/'+str(b)


def verify(d):
    assert set(d) == {'status', 'version', 'protocol_sha256', 'sources', 'index_entry_counts', 'hourly', 'unit_cards',
        'PDF_table_readback', 'empirical_identification_admission', 'physical_validation', 'native_calibration',
        'new_measurements', 'energy_or_COP_computed', 'missing_values_imputed', 'unit_conversion_applied', 'hold_reasons'}
    assert d['status'] == 'PASS' and d['version'] == 'en04/nist-source-body/1.0.0'
    assert d['protocol_sha256'] == digest(HERE/'protocol.json')
    assert d['empirical_identification_admission'] == 'HOLD'
    assert all(d[k] is False for k in ['physical_validation', 'native_calibration', 'energy_or_COP_computed', 'missing_values_imputed', 'unit_conversion_applied'])
    assert d['new_measurements'] == 0
    assert d['hold_reasons'] == [
        'Year2 HVAC and metadata bodies disagree with current index and advertised S3 SHA256/MD5; matching ETags retained separately.',
        'Dehumidifier temperature unit labels conflict between dictionary and metadata; no silent interpretation.',
        'Per-hour valid-minute counts, quality flags, calibration and heat-pump airflow/thermal-output numerator are absent from these selected HVAC CSVs.',
        'November cross-table discrepancy and reversed missing-day prose remain unresolved.']
    indexes = {}
    for label in ['current', 'pinned']:
        with (HERE/'raw'/('hashes-'+label+'.csv')).open(newline='') as f:
            values = list(csv.DictReader(f))
        indexes[label] = {r['#file'].strip(): {k: r[k] for k in ['bytes', 'md5hash', 'sha256hash']} for r in values}
        assert len(values) == len(indexes[label]) == d['index_entry_counts'][label]
    captures = read(HERE/'curl-acquisition.json')['records']
    assert len(captures) == len(d['sources']) == 10
    for s, c in zip(d['sources'], captures, strict=True):
        p = HERE/'raw'/c['request']['path']
        b = p.read_bytes()
        h, m = digest(p), hashlib.md5(b, usedforsecurity=False).hexdigest()
        headers = c['selected_HTTP_headers']
        wanted = {'id': c['request']['id'], 'path': str(p.relative_to(HERE)), 'URL': c['request']['url'],
            'bytes': len(b), 'sha256': h, 'md5': m,
            'S3_SHA256_match': h == headers['x-amz-meta-sha256sum'] if 'x-amz-meta-sha256sum' in headers else None,
            'S3_MD5_match': m == headers['x-amz-meta-md5sum'] if 'x-amz-meta-md5sum' in headers else None,
            'ETag_MD5_match': m == headers['etag'].strip('"') if 'x-amz-meta-md5sum' in headers else None}
        for label, idx in indexes.items():
            expected = idx.get(c['request']['url'])
            wanted[label+'_index'] = expected
            wanted[label+'_index_match'] = (int(expected['bytes']) == len(b) and expected['sha256hash'] == h and expected['md5hash'] == m) if expected else None
        assert s == wanted and c['returncode'] == 0 and c['HTTP_status_chain'] == [200]
    raw = (HERE/'raw/hashes-pinned.csv').read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == '6bc3e9cda1321a0671d6d0418c5328d242cd0280'
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    with zipfile.ZipFile(HERE/'raw/dictionary.docx') as z:
        doc = ET.fromstring(z.read('word/document.xml'))
    docunits = {}
    for tr in doc.iter(ns+'tr'):
        cells = [' '.join(''.join(t.itertext()) for t in cell.iter(ns+'p')).strip() for cell in tr.findall(ns+'tc')]
        if cells and cells[0].startswith('HVAC_'):
            docunits[cells[0]] = cells[-1]
    total = known = missing = 0
    unit_cards = []
    for year in ['Y1', 'Y2']:
        with (HERE/'raw'/('hvac-'+year.lower()+'.csv')).open(newline='') as f:
            table = list(csv.reader(f))
        fields, body = table[0], table[1:]
        meta = {r['']: r for r in csv.DictReader((HERE/'raw'/('metadata-'+year.lower()+'.csv')).open(newline=''))}
        columns = {}
        for col, name in enumerate(fields[1:], 1):
            values, absent = [], {}
            for row in body:
                token = row[col]
                if token in ['', 'NA', 'nan', 'NaN']:
                    absent[token] = absent.get(token, 0)+1
                else:
                    v = Decimal(token)
                    assert v.is_finite()
                    values.append(v)
            columns[name] = {'known': len(values), 'missing': absent, 'negative': sum(v < 0 for v in values),
                'zero': sum(v == 0 for v in values), 'minimum': rat(min(values)) if values else None,
                'maximum': rat(max(values)) if values else None}
            m = meta[name]
            unit_cards.append({'year': year, 'channel': name, 'metadata_unit': m['Units'], 'dictionary_unit': docunits[name],
                'unit_labels_agree': m['Units'].replace('degrees ', '°') == docunits[name],
                'aggregation': m['Aggregation_Method'], 'description': m['Description'], 'metadata_min': m['min_value'], 'metadata_max': m['max_value']})
        seen, previous, gaps, months = set(), None, [], {}
        tape = hashlib.sha256()
        for i, row in enumerate(body):
            t = datetime.strptime(row[0], '%Y-%m-%d %H:%M:%S%z').astimezone(timezone.utc)
            if previous is not None and t-previous != timedelta(hours=1):
                gaps.append({'row': i, 'elapsed_seconds': int((t-previous).total_seconds())})
            seen.add(t)
            previous = t
            month = row[0][:7]
            months.setdefault(month, dict.fromkeys(fields[1:], 0))
            for name, token in zip(fields[1:], row[1:], strict=True):
                absent = token in ['', 'NA', 'nan', 'NaN']
                value = None if absent else rat(Decimal(token))
                months[month][name] += not absent
                tape.update(enc([i, row[0], name, token, value]))
        wanted = {'rows': len(body), 'numeric_slots': len(body)*(len(fields)-1), 'header': fields,
            'first_timestamp': body[0][0], 'last_timestamp': body[-1][0], 'duplicate_UTC_timestamps': len(body)-len(seen),
            'non_hour_steps': gaps, 'channels': columns, 'monthly_known_cells': months, 'all_cell_tape_sha256': tape.hexdigest()}
        assert d['hourly'][year] == wanted
        total += len(body)*(len(fields)-1)
        known += sum(c['known'] for c in columns.values())
        missing += sum(sum(c['missing'].values()) for c in columns.values())
    assert d['unit_cards'] == unit_cards and known+missing == total
    pdf = d['PDF_table_readback']
    assert pdf['critical_November_tokens'] == ['830.4', '832.1'] and pdf['discrepancy_resolved'] is False
    assert pdf['visual_review'] == 'Same assessor inspected complete rendered pages17/20; critical values and dated footnotes agree. Independent human review remains pending.'
    texts = {}
    for page in [17, 20]:
        text = subprocess.check_output(['pdftotext', '-layout', '-f', str(page), '-l', str(page), str(HERE/'raw/article.pdf'), '-']).decode()
        assert hashlib.sha256(text.encode()).hexdigest() == pdf['Poppler_text_sha256'][str(page)]
        texts[page] = text
    # This readback shares Poppler and the written table labels, not a second source assessor.
    cells = pdf['cells']
    with (OWNER/'successors/nist-boundary-parity-v1/table3-rows.tsv').open(newline='') as f:
        frozen3 = list(csv.DictReader(f, delimiter='\t'))
    assert [c for c in cells if c['table'] == 3] == [dict(table=3, year=r['year'], metric=r['metric'], month=m, token=v) for r in frozen3 for m, v in r.items() if m not in ['year', 'metric']]
    with (OWNER/'successors/reported-heatpump-v1/table6-pdf.csv').open(newline='') as f:
        frozen6 = list(csv.DictReader(f))
    expected6 = {(r['year'], r['month'], k): v for r in frozen6 for k, v in r.items() if k not in ['year', 'month']}
    assert {(c['year'], c['month'], c['metric']): c['token'] for c in cells if c['table'] == 6} == expected6
    assert len(cells) == 311 and all(c['token'] in texts[17 if c['table'] == 3 else 20] for c in cells)
    return {'status': 'PASS', 'hourly_numeric_slots': total, 'known_cells': known, 'missing_cells': missing,
        'PDF_selected_cells': 311, 'source_bodies': 10, 'primary_inventory_imported': False,
        'CSV_arithmetic': 'Decimal exact parsing and integer ratios, independent of primary Fraction parser',
        'PDF_text_channel_shared': True, 'independent_human_review': False, 'physical_validation': False}


if __name__ == '__main__':
    result = verify(read(HERE/'results/inventory.json'))
    target = HERE/'results/audit.json'
    if '--check' in sys.argv:
        assert target.read_bytes() == enc(result)
    else:
        with target.open('xb') as f:
            f.write(enc(result))
    print(json.dumps(result))
