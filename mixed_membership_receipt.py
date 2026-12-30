"""Verify an int64-to-binary64 membership mask without lossy numeric promotion."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re

LIMIT = 16 * 1024 * 1024
MAX_ITEMS = 200_000
SCHEMA = "digitwitness.int64-binary64-membership.v1"


def unique_pairs(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate key")
        obj[key] = value
    return obj


def load(raw):
    if len(raw) > LIMIT:
        raise ValueError("byte budget")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)


def read(path):
    with path.open("rb") as stream:
        return stream.read(LIMIT + 1)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def parse_int(value):
    if not isinstance(value, str) or not re.fullmatch(r"0|-?[1-9][0-9]{0,18}", value):
        raise ValueError("canonical int64 decimal string required")
    n = int(value)
    if not -(1 << 63) <= n < (1 << 63):
        raise ValueError("int64 range")
    return n


def parse_float(value):
    if not isinstance(value, str) or len(value) > 32:
        raise ValueError("binary64 hexadecimal string required")
    f = float.fromhex(value)
    if f.hex() != value:
        raise ValueError("canonical float.hex string required")
    return f


def exact_membership_keys(floats):
    """Numeric equality: NaN/inf/fractions cannot match int64; -0 equals 0."""
    keys = set()
    for f in floats:
        if math.isfinite(f):
            n, d = f.as_integer_ratio()
            if d == 1 and -(1 << 63) <= n < (1 << 63):
                keys.add(n)
    return keys


def exact_membership(integers, floats):
    keys = exact_membership_keys(floats)
    return [n in keys for n in integers]


def expected(source):
    src = load(source)
    if (not isinstance(src, dict) or set(src) != {"schema", "integers", "binary64"}
            or src["schema"] != SCHEMA
            or any(not isinstance(src[k], list) or len(src[k]) > MAX_ITEMS for k in ("integers", "binary64"))):
        raise ValueError("source schema/item budget")
    return exact_membership([parse_int(x) for x in src["integers"]], [parse_float(x) for x in src["binary64"]])


def review(source, observed, pin):
    if pin != sha(source):
        raise ValueError("source digest mismatch")
    target = expected(source)
    data = load(observed)
    if (not isinstance(data, dict) or set(data) != {"schema", "source_sha256", "mask"}
            or data["schema"] != SCHEMA or data["source_sha256"] != pin
            or not isinstance(data["mask"], list) or len(data["mask"]) != len(target)
            or any(type(v) is not bool for v in data["mask"])):
        raise ValueError("observed schema, input identity or mask extent")
    actual = data["mask"]
    return {"matched": actual == target, "source_sha256": pin, "observed_sha256": sha(observed),
            "rows": len(target), "expected_matches": sum(target), "observed_matches": sum(actual),
            "false_positive_ordinals": [i for i, (x,y) in enumerate(zip(target, actual)) if not x and y],
            "false_negative_ordinals": [i for i, (x,y) in enumerate(zip(target, actual)) if x and not y]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("observed", type=Path)
    p.add_argument("--require-source-sha256", required=True)
    args = p.parse_args()
    try:
        result = review(read(args.source), read(args.observed), args.require_source_sha256)
    except (ValueError, OSError, TypeError, OverflowError, RecursionError):
        p.exit(2, "mixed membership evidence unavailable\n")
    print(json.dumps(result, sort_keys=True))
    return int(not result["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
