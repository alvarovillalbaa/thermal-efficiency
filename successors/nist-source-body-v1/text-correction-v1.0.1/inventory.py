"""Producer revision1.0.1; schema1.0.0, corrected optional (-) PDF annotation."""
import json
import re
import subprocess
import sys
import record

primary = record.checked_module('inventory')


def matching_rows(text, label, year):
    pattern = re.compile(r'^'+re.escape(label)+r'(?:\s+\(-\))?\s+Yr\.\s*'+year[1:]+r'\s+(.*)$')
    return [m.group(1).split() for line in text.splitlines() if (m := pattern.fullmatch(line.strip()))]


def pdf_tables():
    pages = {n: subprocess.check_output(['pdftotext', '-f', str(n), '-l', str(n), '-layout', str(primary.HERE/'raw/article.pdf'), '-']).decode() for n in [17, 20]}
    head, body = primary.rows(primary.OWNER/'successors/nist-boundary-parity-v1/table3-rows.tsv', '\t')
    labels = {'Q_heat_kWh': 'Heating Load', 'Q_cool_kWh': 'Cooling Load', 'E_heat_kWh': 'Heat Pump Heating',
        'E_cool_kWh': 'Heat Pump Cooling', 'E_WHD_kWh': 'Whole House Dehumidifier', 'E_HRV_kWh': 'Heat Recovery Ventilator'}
    checks = []
    for row in body:
        label = labels[row[0]]+' – Yr. '+row[1][1:]
        line = next(line.strip() for line in pages[17].splitlines() if line.strip().startswith(label))
        tokens = line[len(label):].split()
        assert tokens == row[2:] and len(tokens) == 13
        checks += [dict(table=3, year=row[1], metric=row[0], month=m, token=v) for m, v in zip(head[2:], tokens, strict=True)]
    header, body = primary.rows(primary.OWNER/'successors/reported-heatpump-v1/table6-pdf.csv')
    labels6 = {'Q_heat_kWh': ('Heating Mode', 0), 'E_heat_kWh': ('Heating Mode', 1), 'R_heat_kWh': ('Resistive Heat', 0),
        'COP_heat': ('Heating Mode', 2), 'Q_cool_kWh': ('Cooling Mode', 0), 'E_cool_kWh': ('Cooling Mode', 1), 'COP_cool': ('Cooling Mode', 2)}
    for metric, (label, index) in labels6.items():
        for year in ['Y1', 'Y2']:
            tokens = matching_rows(pages[20], label, year)[index]
            expected = [dict(zip(header, row)) for row in body if row[0] == year]
            assert len(tokens) == len(expected) == 12
            for token, old in zip(tokens, expected, strict=True):
                assert token == old[metric]
                checks.append(dict(table=6, year=year, metric=metric, month=old['month'], token=token))
    assert len(checks) == 311
    return {'cells': checks, 'Poppler_text_sha256': {str(n): primary.hashlib.sha256(v.encode()).hexdigest() for n, v in pages.items()},
        'critical_November_tokens': ['830.4', '832.1'], 'discrepancy_resolved': False,
        'visual_review': 'Same assessor inspected complete rendered pages17/20; critical values and dated footnotes agree. Independent human review remains pending.'}


def analyze():
    primary.pdf_tables = pdf_tables
    return primary.analyze()


if __name__ == '__main__':
    report = analyze()
    target = record.HERE/'results/inventory.json'
    if '--check' in sys.argv:
        assert target.read_bytes() == primary.encode(report)
    else:
        target.parent.mkdir()
        with target.open('xb') as f:
            f.write(primary.encode(report))
    print(json.dumps({'status': 'PASS', 'producer_revision': '1.0.1', 'sha256': record.sha(target),
        'source_bodies': len(report['sources']), 'rows': sum(x['rows'] for x in report['hourly'].values()), 'admission': report['empirical_identification_admission']}))
