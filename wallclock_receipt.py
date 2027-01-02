"""Verify delivered second-resolution clock labels against pinned UTC instants and offsets."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re

UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", re.ASCII)
LABEL = re.compile(r"(\d{4}-\d{2}-\d{2})[ T](\d{2}:\d{2}:\d{2}) ?(Z|[+-]\d{2}(?::?\d{2})?)", re.ASCII)


def parse_utc(value):
    if not isinstance(value, str) or UTC.fullmatch(value) is None:
        raise ValueError("expected whole-second UTC timestamp")
    return datetime.fromisoformat(value[:-1] + "+00:00")


def parse_label(value):
    if not isinstance(value, str):
        raise ValueError("label must be a string")
    m = LABEL.fullmatch(value)
    if m is None:
        raise ValueError("expected dated clock and numeric offset")
    stamp = datetime.fromisoformat(m[1] + "T" + m[2])
    s = m[3]
    if s == "Z":
        minutes = 0
    else:
        digits = s[1:].replace(":", "")
        h, mn = int(digits[:2]), int(digits[2:] or "0")
        if h > 23 or mn > 59:
            raise ValueError("invalid offset")
        minutes = (h * 60 + mn) * (-1 if s[0] == "-" else 1)
        if s[0] == "-" and minutes == 0:
            raise ValueError("unknown negative-zero offset")
    return stamp, minutes


def review_one(utc, minutes, delivered):
    if type(minutes) is not int or not -1439 <= minutes <= 1439:
        raise ValueError("offset_minutes must be a bounded integer")
    inst = parse_utc(utc)
    expected = inst.astimezone(timezone(timedelta(minutes=minutes))).replace(tzinfo=None)
    clock, actual_minutes = parse_label(delivered)
    actual_inst = clock.replace(tzinfo=timezone(timedelta(minutes=actual_minutes))).astimezone(timezone.utc)
    return {"accepted": clock == expected and actual_minutes == minutes,
            "instant_preserved": actual_inst == inst,
            "clock_preserved": clock == expected,
            "offset_preserved": actual_minutes == minutes,
            "expected_clock": expected.isoformat(sep=" "),
            "expected_offset_minutes": minutes,
            "delivered_offset_minutes": actual_minutes}


def roster(rows, fields):
    if not isinstance(rows, list):
        raise ValueError("expected row list")
    index = {}
    for row in rows:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError("unexpected row fields")
        key = row["id"]
        if not isinstance(key, str) or not key or key in index:
            raise ValueError("missing or duplicate row ID")
        index[key] = row
    return index


def review(approved, delivered):
    a = roster(approved, {"id", "utc", "offset_minutes"})
    if not a:
        raise ValueError("empty approved roster")
    d = roster(delivered, {"id", "label"})
    results = []
    for key in sorted(a.keys() & d.keys()):
        record = a[key]
        results.append({"id": key, **review_one(record["utc"], record["offset_minutes"], d[key]["label"])})
    missing, extra = sorted(a.keys()-d.keys()), sorted(d.keys()-a.keys())
    return {"accepted": not missing and not extra and all(r["accepted"] for r in results),
            "missing": missing, "extra": extra, "rows": results}


def reject_pairs(pairs):
    result = {}
    for k, v in pairs:
        if k in result:
            raise ValueError("duplicate JSON member")
        result[k] = v
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved"); p.add_argument("delivered")
    p.add_argument("--require-approved-sha256", required=True)
    args = p.parse_args()
    try:
        raw = Path(args.approved).read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if digest != args.require_approved_sha256:
            raise ValueError("approval digest mismatch")
        result = review(json.loads(raw, object_pairs_hook=reject_pairs),
                        json.loads(Path(args.delivered).read_bytes(), object_pairs_hook=reject_pairs))
    except (OSError, ValueError, OverflowError, TypeError):
        print(json.dumps({"status":"unavailable"}))
        return 2
    print(json.dumps({"approved_sha256":digest, **result}, sort_keys=True))
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
