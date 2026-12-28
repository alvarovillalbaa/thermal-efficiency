"""Exclusive first outcome and externally pinned exact replays."""
import argparse
import record
import model


if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('action', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True); parser.add_argument('--study-sha256')
    args = parser.parse_args(); protocol = record.checked(args.freeze_sha256)
    path = record.STAGE / 'results/study.json'
    if args.action == 'replay' and (not args.study_sha256 or record.sha(path) != args.study_sha256):
        raise ValueError('external first-study pin mismatch')
    result = model.build(protocol, (record.STAGE / 'table6-pmc.tsv').read_text())
    result['freeze_sha256'] = args.freeze_sha256
    if args.action == 'capture':
        record.write(path, result)
    elif path.read_bytes() != record.encoded(result):
        raise ValueError('exact study replay mismatch')
    print({'status': 'PASS', 'study_sha256': record.sha(path), 'summary': result['summary']})
