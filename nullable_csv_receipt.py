"""Compare explicit null-vs-empty CSV delivery with an approved text table.

Restricted dialect: CRLF records, comma separator, quoted strings (including
empty strings), doubled quotes, and unquoted empty fields for null. Fixed
width >= 2 avoids ambiguous physically empty single-column records.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

_FIELD = re.compile(r'"((?:[^"]|"")*)"|(?=[,\r\n]|\Z)')


def decode(text: str, width: int) -> list[list[str | None]]:
    if type(width) is not int or width < 2:
        raise ValueError("width must be an integer >= 2")
    rows = []
    pos = 0
    while pos < len(text):
        row = []
        for column in range(width):
            field = _FIELD.match(text, pos)
            if field is None:
                raise ValueError(f"invalid field at row {len(rows)+1}, column {column+1}")
            value = field.group(1)
            row.append(None if value is None else value.replace('""', '"'))
            pos = field.end()
            if column < width - 1:
                if text[pos:pos+1] != ",":
                    raise ValueError(f"wrong field count at row {len(rows)+1}")
                pos += 1
        if text[pos:pos+2] != "\r\n":
            raise ValueError(f"expected CRLF at row {len(rows)+1}")
        pos += 2
        rows.append(row)
    return rows


def review(text: str, expected: list[list[str | None]], width: int) -> dict:
    if type(expected) is not list or any(
        type(row) is not list or len(row) != width
        or any(value is not None and type(value) is not str for value in row)
        for row in expected
    ):
        raise ValueError("expected a fixed-width JSON table of strings or null")
    actual = decode(text, width)
    mismatches = [
        [i + 1, j + 1]
        for i, (left, right) in enumerate(zip(expected, actual))
        for j, (a, b) in enumerate(zip(left, right))
        if a != b
    ]
    return {
        "accepted": len(expected) == len(actual) and not mismatches,
        "expected_rows": len(expected),
        "actual_rows": len(actual),
        "differing_cells": mismatches,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("expected", type=Path)
    parser.add_argument("received", type=Path)
    parser.add_argument("--width", required=True, type=int)
    args = parser.parse_args()
    try:
        # Byte decoding preserves CRLF inside quoted fields; universal newline
        # translation would change the very content being verified.
        expected = json.loads(args.expected.read_bytes().decode("utf-8"))
        result = review(args.received.read_bytes().decode("utf-8"), expected, args.width)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Invalid input: {exc}\n")
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["accepted"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
