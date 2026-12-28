"""Correct an unsupported documentary claim; preserve every prior result."""
import csv
from decimal import Decimal
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as E
import zipfile

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent
CANDIDATE = PARENT/'text-correction-v1.0.1/results/inventory.json'


def enc(v):
    return (json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def review():
    d = json.loads(CANDIDATE.read_bytes())
    ns = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
    with zipfile.ZipFile(PARENT/'raw/dictionary.docx') as z:
        root = E.fromstring(z.read('word/document.xml'))
    doc = {}
    for row in root.iter(ns+'tr'):
        cells = [' '.join(''.join(p.itertext()) for p in cell.iter(ns+'p')).strip() for cell in row.findall(ns+'tc')]
        if cells and cells[0].startswith('HVAC_'):
            doc[cells[0]] = cells[-1]
    cards, invalid, negatives = [], [], []
    for year in ['Y1', 'Y2']:
        with (PARENT/'raw'/('metadata-'+year.lower()+'.csv')).open(newline='') as f:
            meta = {r['']: r for r in csv.DictReader(f)}
        with (PARENT/'raw'/('hvac-'+year.lower()+'.csv')).open(newline='') as f:
            reader = csv.DictReader(f)
            for name in reader.fieldnames[1:]:
                unit = meta[name]['Units'].replace('degrees ', '°')
                assert unit == doc[name]
                cards.append({'year': year, 'channel': name, 'metadata_unit': meta[name]['Units'], 'dictionary_unit': doc[name], 'labels_agree': True})
            for i, row in enumerate(reader):
                for name, value in row.items():
                    if name == 'Timestamp' or value in ['', 'NA', 'NaN', 'nan']:
                        continue
                    unit = doc[name]
                    if unit in ['°C', '°F']:
                        # Exact SI offset and Fahrenheit scale; no interpretation repair.
                        kelvin = F(value)+F(27315, 100) if unit == '°C' else (F(value)+F(45967, 100))*F(5, 9)
                        if kelvin < 0:
                            invalid.append({'year': year, 'row': i, 'timestamp': row['Timestamp'], 'channel': name,
                                'token': value, 'declared_unit': unit, 'literal_kelvin': str(kelvin)})
                    if unit == 'W' and Decimal(value) < 0:
                        negatives.append({'year': year, 'row': i, 'timestamp': row['Timestamp'], 'channel': name, 'token': value})
    assert len(cards) == 20 and all(c['unit_labels_agree'] for c in d['unit_cards'])
    assert d['hold_reasons'][1] == 'Dehumidifier temperature unit labels conflict between dictionary and metadata; no silent interpretation.'
    return {'status': 'PASS', 'version': 'en04/nist-source-body/review/1.0.2',
        'candidate_inventory_sha256': sha(CANDIDATE), 'candidate_audit_sha256': sha(CANDIDATE.parent/'audit.json'),
        'unsupported_candidate_claim': d['hold_reasons'][1],
        'corrected_interpretation': 'All20 metadata/dictionary HVAC unit labels agree. The initial partial-source review and hardcoded candidate hold reason were wrong; no unit-label conflict is established.',
        'unit_cards': cards, 'below_absolute_zero_literal_cells': invalid, 'negative_power_literal_cells': negatives,
        'physical_interpretation': 'The literal declared-unit temperature channel contains values below absolute zero. This rejects literal physical-temperature admission, not the existence of the raw bytes; encoding/sentinel/measurement cause is unresolved. No repair or filtering is applied. Negative power is retained without interpreting its cause.',
        'empirical_identification_admission': 'HOLD',
        'supported_hold_reasons': [d['hold_reasons'][0], 'Literal declared-unit temperatures include sub-zero kelvin values; source encoding, quality and calibration remain unresolved.', d['hold_reasons'][2], d['hold_reasons'][3]],
        'original_reports_and_sources_changed': False, 'physical_validation': False, 'unit_conversion_for_calibration': False,
        'new_independent_confirmation': False, 'new_measurements': 0}


if __name__ == '__main__':
    result = review()
    target = HERE/'review.json'
    if '--check' in sys.argv:
        assert target.read_bytes() == enc(result)
    else:
        with target.open('xb') as f:
            f.write(enc(result))
    print(json.dumps({'status': 'PASS', 'sha256': sha(target), 'unit_labels_agree': len(result['unit_cards']),
        'below_zero_kelvin_literal_cells': len(result['below_absolute_zero_literal_cells']),
        'negative_power_literal_cells': len(result['negative_power_literal_cells']), 'admission': 'HOLD'}))
