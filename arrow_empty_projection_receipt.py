"""Bounded cardinality receipt for a trusted, zero-column Arrow IPC delivery."""
import argparse
import json
from pathlib import Path

MAX_ROWS = 1 << 40
MAX_BYTES = 8 * 1024 * 1024
MAX_BATCHES = 100_000


def review(expected_rows, observed_rows, observed_columns):
    if any(type(n) is not int or not 0 <= n <= MAX_ROWS
           for n in (expected_rows, observed_rows, observed_columns)):
        raise ValueError("counts must be bounded nonnegative integers")
    return {
        "expected_rows": expected_rows, "observed_rows": observed_rows,
        "expected_columns": 0, "observed_columns": observed_columns,
        "row_count_matches": expected_rows == observed_rows,
        "zero_columns": observed_columns == 0,
        "matched": expected_rows == observed_rows and observed_columns == 0,
    }


def capture(path, form):
    """Use the native IPC reader; do not infer cardinality from columns or size."""
    import pyarrow as pa
    if form not in ("file", "stream"):
        raise ValueError("explicit IPC form required")
    with Path(path).open("rb") as source:
        data = source.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("IPC byte cap exceeded")
    reader = getattr(pa.ipc, "open_" + form)(pa.BufferReader(data))
    columns = len(reader.schema)
    batches = (reader.get_batch(i) for i in range(reader.num_record_batches)) if form == "file" else iter(reader)
    rows = 0
    for i, batch in enumerate(batches, 1):
        if i > MAX_BATCHES:
            raise ValueError("batch cap exceeded")
        if batch.num_columns != columns:
            raise ValueError("inconsistent schema")
        rows += batch.num_rows
        if rows > MAX_ROWS:
            raise ValueError("row cap exceeded")
    return rows, columns


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ipc", type=Path, help="trusted local Arrow IPC artifact")
    parser.add_argument("--form", choices=("file", "stream"), required=True)
    parser.add_argument("--expected-rows", type=int, required=True)
    args = parser.parse_args(argv)
    try:
        result = review(args.expected_rows, *capture(args.ipc, args.form))
    except Exception as exc:
        print(json.dumps({"status": "unavailable", "reason": type(exc).__name__}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0 if result["matched"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
