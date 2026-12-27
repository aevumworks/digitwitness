"""Compare explicit-offset event timestamps by stable ID, never naive local time."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re

MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 50000
STAMP = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?(?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])\Z")
PIN = re.compile(r"[0-9a-f]{64}\Z")


def load(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("byte budget")
    reader = csv.reader(io.StringIO(raw.decode("utf-8"), newline=""), strict=True)
    if next(reader, None) != ["id", "timestamp"]:
        raise ValueError("explicit event CSV header required")
    rows = {}
    for row in reader:
        if len(row) != 2 or len(rows) >= MAX_ROWS:
            raise ValueError("row shape or budget")
        key, value = row
        if not key or len(key) > 256 or key in rows or not STAMP.fullmatch(value) or value.endswith("-00:00"):
            raise ValueError("ambiguous ID or timestamp")
        rows[key] = datetime.fromisoformat(value).astimezone(timezone.utc)
    if not rows:
        raise ValueError("empty roster")
    return rows


def review(approved, observed, pin):
    approved_sha = hashlib.sha256(approved).hexdigest()
    if not PIN.fullmatch(pin) or pin != approved_sha:
        raise ValueError("approval pin mismatch")
    a, b = load(approved), load(observed)
    missing = a.keys() - b.keys()
    extra = b.keys() - a.keys()
    changed = [key for key in a.keys() & b.keys() if a[key] != b[key]]
    return {"matched": not (missing or extra or changed), "approved_sha256": approved_sha,
            "observed_sha256": hashlib.sha256(observed).hexdigest(),
            "approved_events": len(a), "observed_events": len(b),
            "missing": len(missing), "unexpected": len(extra), "changed_instant": len(changed)}


def read(path):
    with path.open("rb") as stream:
        return stream.read(MAX_BYTES + 1)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved", type=Path)
    p.add_argument("observed", type=Path)
    p.add_argument("--require-approved-sha256", required=True)
    a = p.parse_args()
    try:
        r = review(read(a.approved), read(a.observed), a.require_approved_sha256)
    except (ValueError, OSError, OverflowError, csv.Error):
        p.exit(2, "event instant evidence unavailable\n")
    print(json.dumps(r, sort_keys=True))
    return int(not r["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
