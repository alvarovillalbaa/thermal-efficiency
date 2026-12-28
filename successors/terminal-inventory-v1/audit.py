"""Recompute every endpoint with secondary arithmetic and direct closed map."""
import argparse
from fractions import Fraction as Q
import record
from mathlib import analyze


def is_interval(obj):
    if not isinstance(obj, (tuple, list)) or len(obj) != 2:
        return False
    try:
        return all(isinstance(v, (str, Q)) and Q(v).denominator > 0 for v in obj)
    except (ValueError, ZeroDivisionError):
        return False


def compare(outer, inner, where='study'):
    if is_interval(outer) and is_interval(inner):
        a, b = map(Q, outer)
        c, d = map(Q, inner)
        if not a <= c <= d <= b:
            raise ValueError('interval does not enclose independent result:'+where)
        return 1
    if isinstance(inner, dict):
        if not isinstance(outer, dict) or set(outer) != set(inner):
            raise ValueError('record keys:'+where)
        return sum(compare(outer[k], v, where+'/'+k) for k, v in inner.items())
    if isinstance(inner, (tuple, list)):
        if not isinstance(outer, (tuple, list)) or len(outer) != len(inner):
            raise ValueError('record length:'+where)
        return sum(compare(a, b, where+'/'+str(i)) for i, (a, b) in enumerate(zip(outer, inner)))
    if outer != record.pack(inner) or type(outer) is not type(record.pack(inner)):
        raise ValueError('record scalar:'+where)
    return 0


def verify(obj, pin):
    expected = analyze(secondary=True)
    expected['freeze_sha256'] = pin
    expected['source_binding_sha256'] = record.sha(record.HERE/'source-binding.json')
    intervals = compare(obj, expected)
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin,
            'study_sha256': record.sha(record.HERE/'results/study.json'),
            'independently_enclosed_intervals': intervals, 'counts': expected['counts'],
            'closed_path_evaluation': 'independent96bit_direct_affine_propagation',
            'shared_join_and_interval_operations': True, 'physical_validation': False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('mode', choices=['capture', 'replay'])
    parser.add_argument('--freeze-sha256', required=True)
    parser.add_argument('--study-sha256', required=True)
    parser.add_argument('--audit-sha256')
    args = parser.parse_args()
    record.checked(args.freeze_sha256)
    assert record.sha(record.HERE/'results/study.json') == args.study_sha256
    result = verify(record.load(record.HERE/'results/study.json'), args.freeze_sha256)
    path = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(path, result)
    else:
        assert args.audit_sha256 and record.sha(path) == args.audit_sha256
        assert path.read_bytes() == record.encoded(result)
    print(record.encoded(result).decode(), end='')


if __name__ == '__main__':
    main()
