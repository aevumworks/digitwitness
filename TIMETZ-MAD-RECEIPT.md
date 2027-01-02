# Linear UTC time-of-day dispersion

A median absolute deviation may return an INTERVAL and still be wrong.
Motivation: [DuckDB #31192](https://github.com/duckdb/duckdb/issues/31192).

Actual DuckDB 1.5.6 and 2.0.1 queries use 36 invented rosters in each
version: six sample shapes (odd/even, duplicates, constant and small
microsecond quantities) and six fixed-offset patterns. The clock labels
are different representations of known same-day UTC points. Independent
exact rational arithmetic computes the median and absolute deviations.
We check that native intervals have no year/month part before converting
their day/second/microsecond parts to integer microseconds.

| Release | Direct TIMETZ MAD correct | Explicit UTC TIME MAD correct |
|---|---:|---:|
| 1.5.6 | 4/36 | 36/36 |
| 2.0.1 | 4/36 | 36/36 |

64 of 72 direct results differ from the exact linear contract. On
these rosters, `mad(CAST(timezone('UTC', t) AS TIME))` matches all 72
exactly. This is **not** a generic time-of-day statistics definition:
it assumes every UTC coordinate falls in the same declared day, no
wrap, and linear, not circular, distance. Date-specific timezone rules,
midnight-crossing observations and missing values are outside scope.
The native rosters have integral exact MAD values; fractions of a
microsecond are retained as rational numbers by the receipt and never
silently rounded. No upstream changes or claims about other functions.

## Verify a delivered MAD with no dependencies

Approved JSON is `{"labels":["10:00:00Z","10:00:00+01:00","10:00:00+02:00"]}`.
Delivered JSON is `{"mad_us":3600000000}`. Use the independently
prepared approval SHA-256.

```sh
python -S -B timetz_mad_receipt.py approved.json delivered.json --require-approved-sha256 APPROVED_HASH
```

Exit 0 accepted, 1 different, 2 invalid/unavailable. The label grammar
accepts explicit numeric offsets or Z and up to six decimal places.
If the UTC coordinate falls outside the assumed day it refuses to
decide. Input files remain unchanged.

```sh
python -S -B -m unittest test_timetz_mad_receipt
# with pinned DuckDB installed
python -B timetz_mad_native.py
```

Tests cover 400 seeded rosters using the standard library statistics
oracle, fractional results, invalid ranges and actual CLI exits.

## Replay one actual DuckDB 2.0.1 result pair

```sh
python -S -B timetz_mad_receipt.py examples/timetz-mad/approved.json examples/timetz-mad/native-normalized.json --require-approved-sha256 49f9bca2aa1c7b7f697f9bcc7fd380b7eb0a9b27befed3ea5c13bfb7860c1db1
python -S -B timetz_mad_receipt.py examples/timetz-mad/approved.json examples/timetz-mad/native-direct.json --require-approved-sha256 49f9bca2aa1c7b7f697f9bcc7fd380b7eb0a9b27befed3ea5c13bfb7860c1db1
```

The first exits 0; the second exits 1. The independently pinned roster
is three UTC clocks at 09:00, 10:00 and 12:00; its exact median absolute
deviation is one hour.

See also [exact odd UTC window median receipt](TIMETZ-WINDOW-RECEIPT.md) for independent acceptance of native window outputs.
