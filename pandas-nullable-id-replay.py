"""Replay integer identity loss after CSV type inference on synthetic rows."""
import csv
from decimal import Decimal
from io import StringIO
import json

import pandas as pd


FULL = "row,id\na,9007199254740992\nb,9007199254740993\nc,9007199254740995\n"
WITH_NULL = FULL + "d,\n"


def read_exact(text):
    """Independent decimal CSV decoder; blank is absent, not integer zero."""
    result = {}
    for row in csv.DictReader(StringIO(text)):
        key = row["row"]
        if not key or key in result:
            raise ValueError("expected unique nonempty row labels")
        token = row["id"]
        if token == "":
            result[key] = None
            continue
        number = Decimal(token)
        if not number.is_finite() or number != number.to_integral_value():
            raise ValueError("expected integer or blank")
        result[key] = int(number)
    return result


def compare(source, frame):
    before = read_exact(source)
    after = read_exact(frame.to_csv(index=False))
    if before.keys() != after.keys():
        raise ValueError("row labels changed")
    return {
        "rows": len(after),
        "dtype": str(frame["id"].dtype),
        "distinct_nonempty_ids": len({v for v in after.values() if v is not None}),
        "missing_ids": sum(v is None for v in after.values()),
        "changed_labels": sorted(k for k, v in after.items() if v != before[k]),
    }


def replay():
    full = pd.read_csv(StringIO(FULL))
    inferred = pd.read_csv(StringIO(WITH_NULL))
    late = inferred.astype({"id": "Int64"})
    cases = {
        "complete_default": compare(FULL, full),
        "nullable_default": compare(WITH_NULL, inferred),
        "late_nullable_integer": compare(WITH_NULL, late),
        "explicit_nullable_integer": compare(
            WITH_NULL, pd.read_csv(StringIO(WITH_NULL), dtype={"id": "Int64"})),
        "explicit_text": compare(
            WITH_NULL, pd.read_csv(StringIO(WITH_NULL), dtype={"id": "string"})),
        "nullable_backend": compare(
            WITH_NULL, pd.read_csv(StringIO(WITH_NULL), dtype_backend="numpy_nullable")),
    }
    return {"pandas": pd.__version__, "cases": cases}


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))
