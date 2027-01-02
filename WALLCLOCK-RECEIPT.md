# Same instant, wrong displayed time zone

A clock label may describe the correct instant yet be delivered in the
wrong requested wall-clock zone. Independently check both local clock
and numeric UTC offset, including repeated local times at a DST fold.

Motivation: [DuckDB #31198](https://github.com/duckdb/duckdb/issues/31198).
The actual DuckDB 1.5.6 and 2.0.1 wheels were run on six fixed UTC instants
and six time zones, including a half-hour and quarter-hour zone, a
spring-forward transition, a fall-back fold, and a year boundary.
The source offsets were computed independently with Python zoneinfo.
The second-resolution formatter was called in both argument orders.

| Release and type | Data-first correct | Format-first correct |
| --- | ---: | ---: |
| 1.5.6 TIMESTAMPTZ | 36/36 | 6/36 |
| 2.0.1 TIMESTAMPTZ | 36/36 | 6/36 |
| 2.0.1 TIMESTAMPTZ_NS | 36/36 | 6/36 |

All 216 returned labels represent the original UTC instant, but 90
format-first labels display the wrong wall clock and offset. The
format-first UTC controls pass. This is not a test of nanosecond
precision, arbitrary format strings, or all historical timezone rules.

A dependency-free receipt takes an **independently approved per-instant
numeric offset**, rather than inferring intended offset from the output.
Format input as a JSON array of objects such as:

```json
[{"id":"sample","utc":"2024-03-01T12:00:00Z","offset_minutes":330}]
```

Delivered JSON contains `[{"id":"sample","label":"2024-03-01 17:30:00 +05:30"}]`.
Supply the SHA-256 of the independently approved file:

```sh
python -S -B wallclock_receipt.py approved.json delivered.json --require-approved-sha256 APPROVED_HASH
```

Exit 0 = rows and labels accepted; 1 = missing/extra or mismatch; 2 =
malformed input/unavailable. Order-independent IDs must be unique. Numeric
offsets accept ±HH, ±HHMM and ±HH:MM (or Z); unknown negative-zero offset
is rejected. The tool checks whole seconds only, not time-zone names,
subseconds, ambiguous named-zone policy, leap seconds or other formatting.
The approved offset must be separately established for each instant.
Files are not changed.

```sh
python -S -B -m unittest test_wallclock_receipt
# With the pinned DuckDB version installed:
python -B wallclock_native.py
```

The native captures include every actual returned label and acceptance
decision. No upstream issue or implementation was modified.

## Try the real returned labels

The three-row example covers a quarter-hour zone across New Year and
two distinct instants sharing the same local time at the fall-back fold.
Both delivered JSON files come from actual DuckDB 2.0.1 query results.

```sh
python -S -B wallclock_receipt.py examples/wallclock/approved.json examples/wallclock/data-first.json --require-approved-sha256 88257dd3fd077c2355d380c183f46ff1ea4dae61f07102ceb88454c4cacb7db3
python -S -B wallclock_receipt.py examples/wallclock/approved.json examples/wallclock/format-first.json --require-approved-sha256 88257dd3fd077c2355d380c183f46ff1ea4dae61f07102ceb88454c4cacb7db3
```

First command exits 0, second exits 1, even though every displayed
label denotes the original instant.
