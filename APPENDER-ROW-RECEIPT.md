# Appended rows can retain the right total but wrong identities

DuckDB [issue #31113](https://github.com/duckdb/duckdb/issues/31113)
reports an ordinary C QueryAppender name collision. This independently
tests two invented rows in an in-memory DuckDB v2.0.1 database.

Approved rows (ID, amount): (1,25), (2,75).
The CTE contains (1,75), (2,25). Both sets have two rows and sum 100.

Five actual C API calls sequences (create/append/end/flush/destroy)
all returned success, and all five stored expected count and total.
The two noncolliding controls stored the correct pairs. The three
colliding cases (default, explicit, case-insensitive) stored swapped
amounts. The receiver checks each ID and amount from an independently
approved roster; all three wrong deliveries fail.

```sh
python -S -B -m unittest test_appender_row_receipt
```

Native replay uses the official v2.0.1 Linux amd64 shared library
archive and the included C program. See the workflow for the pinned
archive digest and compiler command. The program is restricted to an
invented in-memory table; it never uses a real database file.

For your trusted integer row pairs, prepare a JSON array such as
`[[1,25],[2,75]]` with unique approved IDs, then export the actual
rows as the same JSON shape. Order may differ; missing/extra/duplicate
IDs and changed values are distinguished.

```sh
python -S -B appender_row_receipt.py approved.json actual.json --require-plan-sha256 APPROVED_PLAN_SHA256
```

Exit 0 exact match, 1 discrepancy, 2 unavailable. Signed 64-bit
integer IDs/values only; no database mutation, SQL parsing, join
construction or guarantee about other DuckDB execution paths.
