"""Compare selected SQLite scalar values by integer key and storage class."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import struct
import sys

MAX_ROWS = 100_000
MAX_VALUE = 1_048_576
MAX_BYTES = 64 * 1024 * 1024


def ident(value):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", value):
        raise ValueError("plain ASCII SQL identifiers required")
    return '"' + value + '"'


def capture(path, table, key, column):
    t, k, c = map(ident, (table, key, column))
    path = Path(path).resolve(strict=True)
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("BEGIN")
        if db.execute("PRAGMA encoding").fetchone()[0] != "UTF-8":
            raise ValueError("UTF-8 database required")
        tables = db.execute("PRAGMA main.table_list").fetchall()
        if not any(row[:3] == ("main", table, "table") for row in tables):
            raise ValueError("ordinary main table required")
        columns = db.execute(f"PRAGMA main.table_xinfo({t})").fetchall()
        names = {r[1]: r for r in columns}
        if key == column or key not in names or column not in names:
            raise ValueError("distinct existing key and value columns required")
        if (names[key][2].upper() != "INTEGER" or names[key][5] != 1
                or sum(bool(r[5]) for r in columns) != 1):
            raise ValueError("single primary key required")
        rows = {}
        size = 0
        for uid, kind, length, value in db.execute(
            f"SELECT {k}, typeof({c}), CASE WHEN typeof({c}) IN ('text','blob') "
            f"THEN length(CAST({c} AS BLOB)) END, "
            f"CASE WHEN typeof({c}) IN ('integer','real') THEN {c} "
            f"WHEN typeof({c}) IN ('text','blob') AND length(CAST({c} AS BLOB)) <= ? "
            f"THEN CAST({c} AS BLOB) END "
            f"FROM main.{t} ORDER BY {k} LIMIT ?",
            (MAX_VALUE, MAX_ROWS + 1),
        ):
            if type(uid) is not int or uid in rows or len(rows) >= MAX_ROWS:
                raise ValueError("bounded unique integer keys required")
            if kind == "integer" and type(value) is int:
                payload = struct.pack(">q", value)
            elif kind == "real" and type(value) is float:
                payload = struct.pack(">d", value)
            elif kind == "null" and value is None:
                payload = b""
            elif kind in ("text", "blob"):
                if type(value) is not bytes or length != len(value) or length > MAX_VALUE:
                    raise ValueError("value exceeds byte budget")
                if kind == "text":
                    value.decode("utf-8", errors="strict")
                payload = value
            else:
                raise ValueError("unexpected SQLite scalar projection")
            size += len(payload)
            if size > MAX_BYTES:
                raise ValueError("total byte budget exceeded")
            rows[uid] = (kind, hashlib.sha256(payload).hexdigest())
        return rows


def compare(expected, received):
    shared = expected.keys() & received.keys()
    changed = sum(expected[k] != received[k] for k in shared)
    missing = len(expected.keys() - received.keys())
    extra = len(received.keys() - expected.keys())
    return {"expected_rows": len(expected), "received_rows": len(received),
            "changed_rows": changed, "missing_rows": missing, "extra_rows": extra,
            "matches": not (changed or missing or extra)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved")
    p.add_argument("restored")
    p.add_argument("--table", required=True)
    p.add_argument("--key", required=True)
    p.add_argument("--column", required=True)
    a = p.parse_args()
    try:
        result = compare(*[capture(path, a.table, a.key, a.column)
                           for path in (a.approved, a.restored)])
    except (OSError, ValueError, sqlite3.Error):
        print("unavailable: unsupported or unreadable selected database", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result["matches"] else 1


if __name__ == "__main__":
    sys.exit(main())
