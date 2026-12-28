"""Capture once or byte-replay the source-bound complete finite matrix."""
import argparse
import record
from mathlib import analyze


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256')
    args = parser.parse_args()
    record.checked(args.freeze_sha256)
    result = analyze()
    result['freeze_sha256'] = args.freeze_sha256
    result['source_binding_sha256'] = record.sha(record.HERE/'source-binding.json')
    path = record.HERE/'results/study.json'
    if args.mode == 'capture':
        record.write(path, result)
    else:
        assert args.study_sha256 and record.sha(path) == args.study_sha256
        assert path.read_bytes() == record.encoded(result)
    print(record.encoded({'status': 'PASS', 'mode': args.mode, 'counts': result['counts'], 'study_sha256': record.sha(path)}).decode(), end='')


if __name__ == '__main__':
    main()
