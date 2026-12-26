"""Compare selected JSON number values by independent string record keys."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

MAX_BYTES = 4 * 1024 * 1024
MAX_ROWS = 10000


def number(token):
    if len(token) > 256:
        raise ValueError('number token exceeds review budget')
    try:
        value = Decimal(token)
    except InvalidOperation as exc:
        raise ValueError('invalid decimal') from exc
    if not value.is_finite() or abs(value.as_tuple().exponent) > 10000:
        raise ValueError('unsupported decimal range')
    return value


def constant(_):
    raise ValueError('non-JSON number')


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON member')
        result[key] = value
    return result


def read(path):
    with path.open('rb') as stream:
        raw = stream.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError('JSON file exceeds review budget')
    return raw.decode('utf-8')


def rows(text, key, fields, *, reference):
    if len(text.encode('utf-8')) > MAX_BYTES:
        raise ValueError('JSON exceeds review budget')
    data = json.loads(text, parse_int=number, parse_float=number,
                      parse_constant=constant, object_pairs_hook=unique)
    if not isinstance(data, list) or len(data) > MAX_ROWS or (reference and not data):
        raise ValueError('expected a bounded JSON array and nonempty reference')
    result = {}
    for i, row in enumerate(data):
        if not isinstance(row, dict) or not isinstance(row.get(key), str) or not row[key]:
            raise ValueError('missing string row key')
        if row[key] in result:
            raise ValueError('duplicate row key')
        if reference and any(not isinstance(row.get(f), Decimal) for f in fields):
            raise ValueError('reference must contain every selected numeric field')
        result[row[key]] = i, row
    return result


def compare(approved, delivered, key, fields, *, preserve_signed_zero=False):
    if not key or not 1 <= len(fields) <= 32 or len(set(fields)) != len(fields) or key in fields or not all(fields):
        raise ValueError('distinct nonempty key and numeric field names required')
    left = rows(approved, key, fields, reference=True)
    right = rows(delivered, key, fields, reference=False)
    absent = [i for k, (i, _) in left.items() if k not in right]
    extra = [i for k, (i, _) in right.items() if k not in left]
    changes = []
    for k, (i, a) in left.items():
        if k not in right:
            continue
        j, b = right[k]
        for field in fields:
            if field not in b:
                reason = 'missing_field'
            elif not isinstance(b[field], Decimal):
                reason = 'non_numeric_type'
            elif b[field] != a[field]:
                reason = 'different_value'
            elif (preserve_signed_zero and a[field].is_zero() and b[field].is_zero()
                  and a[field].is_signed() != b[field].is_signed()):
                reason = 'different_zero_sign'
            else:
                continue
            changes.append({'reference_index': i, 'delivery_index': j, 'field': field, 'status': reason})
    return {**({'preserve_signed_zero': True} if preserve_signed_zero else {}),
            'matched': not (absent or extra or changes), 'reference_rows': len(left),
            'delivered_rows': len(right), 'missing_reference_indices': absent,
            'added_delivery_indices': extra, 'changes': changes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('approved', type=Path)
    parser.add_argument('delivered', type=Path)
    parser.add_argument('--key', required=True)
    parser.add_argument('--field', required=True, action='append')
    parser.add_argument('--preserve-signed-zero', action='store_true', help='also require the sign of exact zero values')
    args = parser.parse_args(argv)
    try:
        result = compare(read(args.approved), read(args.delivered), args.key, args.field,
                         preserve_signed_zero=args.preserve_signed_zero)
    except (OSError, UnicodeError, ValueError, RecursionError) as e:
        parser.exit(2, f'review unavailable: {type(e).__name__}\n')
    print(json.dumps(result, sort_keys=True))
    return int(not result['matched'])


if __name__ == '__main__':
    raise SystemExit(main())
