"""Independent real PyArrow reader replay for nullable CSV transport."""
import csv
import io
import itertools
import json

import pyarrow as pa
import pyarrow.csv as pacsv

from nullable_csv_receipt import decode

VALUES = [None, "", "0", "NA", "甲", 'a"b', "a,b", "a\r\nb", "\n", "\r"]


def main():
    rows = [list(values) for values in itertools.product(VALUES, repeat=2)]
    stream = io.StringIO(newline="")
    csv.writer(stream, quoting=csv.QUOTE_NOTNULL).writerows(rows)
    raw = stream.getvalue()
    expected = [dict(zip(("a", "b"), row)) for row in rows]
    native = {}
    for quoted_null in (True, False):
        table = pacsv.read_csv(
            pa.py_buffer(raw.encode("utf-8")),
            read_options=pacsv.ReadOptions(column_names=["a", "b"]),
            parse_options=pacsv.ParseOptions(newlines_in_values=True, ignore_empty_lines=False),
            convert_options=pacsv.ConvertOptions(
                column_types={"a": pa.string(), "b": pa.string()},
                strings_can_be_null=True, quoted_strings_can_be_null=quoted_null,
                null_values=[""],
            ),
        )
        received = table.to_pylist()
        if len(received) != len(expected):
            raise AssertionError("row count changed")
        native[str(quoted_null).lower()] = sum(a == b for a, b in zip(expected, received))
        if not quoted_null and received != expected:
            raise AssertionError("explicit nullable dialect not preserved")
    if native != {"true": 81, "false": 100} or decode(raw, 2) != rows:
        raise AssertionError("expected disagreements or receipt did not reproduce")
    print(json.dumps({"rows": len(rows), "pyarrow": pa.__version__, "exact_rows_by_quoted_null": native,
                      "receiver_receipt_exact": 100}, ensure_ascii=False))


if __name__ == "__main__":
    main()
