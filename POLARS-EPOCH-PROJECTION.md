# Exact epoch seconds without nanosecond range narrowing

A date column can remain valid at the file/table level while an epoch
projection drops historical or future rows. [Polars issue 31947](https://github.com/pola-rs/polars/issues/31947)
reports that EXTRACT(EPOCH) and DATE_PART may force a narrower i64
nanosecond representation.

Given explicitly declared unit and raw integer ticks, the independent
projection returns **exact decimal strings**, not a float64 SQL function
replacement. Signed fractional seconds, nulls and a nonnegative-ID
roster are preserved. For one local CSV:

```csv
id,ticks
old,-1
future,253402300799999999
missing,
```

```sh
python -S -B exact_epoch_projection.py ticks.csv --unit us
```

Supported units s/ms/us/ns/day (i64 timestamp ticks, i32 date days
from the epoch). Empty tick means null; canonical integer text required,
never read through binary64. The command returns JSON with source IDs and
decimal strings and the exact nonnegative ID roster. No file writes.
The caller must independently confirm the unit and UTC-epoch semantics;
this is not local-time conversion, SQL rewriting, or a timezone rule.

## Native SQL experiment

Polars 1.44.2 and 2.2.0 produced identical controlled results across
8 local SQL projection cases per version (ms/us/ns/day, EXTRACT and
DATE_PART). Historical 1500 and far-future 9999 are valid invented
timestamps. In both versions, 16 finite ms/us values became null across
the four queries; nonnegative filter lost two future IDs in each of
those four queries. Two Date queries errored. 12 numeric outputs differed
from the independently rounded float64 reference, e.g. -1 ns gave
-9.999999717180685e-10 rather than -1e-9 (a near-zero arithmetic error,
not a sign flip). All native raw integer readbacks and exact decimal
projections, including date and ns controls, matched independent rational
oracle values. No database/server, customer data, or upstream fix claimed.

```sh
python -m pip install polars==2.2.0
python -B polars_epoch_native.py
python -S -B -m unittest test_exact_epoch_projection
```

[Actual native observations](polars-epoch-observed.json) include both
raw SQL float results and exact seconds strings.
