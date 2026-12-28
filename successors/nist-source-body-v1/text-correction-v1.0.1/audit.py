"""Invoke the unchanged frozen Decimal auditor on the corrected producer output."""
import json
import sys
import record

auditor = record.checked_module('audit')


if __name__ == '__main__':
    result = auditor.verify(auditor.read(record.HERE/'results/inventory.json'))
    target = record.HERE/'results/audit.json'
    if '--check' in sys.argv:
        assert target.read_bytes() == auditor.enc(result)
    else:
        with target.open('xb') as f:
            f.write(auditor.enc(result))
    print(json.dumps(result))
