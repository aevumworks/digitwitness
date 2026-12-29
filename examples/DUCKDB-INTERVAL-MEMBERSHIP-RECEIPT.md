# Direct INTERVAL equality and list membership can disagree

[DuckDB's documented comparison policy](https://duckdb.org/docs/2.0/sql/data_types/interval#equality-and-comparison)
uses a fixed 30-day month and 24-hour day solely for comparisons.
Adding a calendar month to a date is not the same operation.
[Issue #30929](https://github.com/duckdb/duckdb/issues/30929) describes
a discrepancy when equivalent intervals are nested in UNION or MAP.

Two actual DuckDB releases, 1.5.6 and 2.0.1, each ran eight non-null
list combinations across five wrappers (plain interval, UNION, MAP,
STRUCT and singleton LIST), using native list functions and a separate
direct-equality EXISTS/NOT EXISTS rewrite: 160 total real queries.

* 1.5.6 native: 30/40 query results differ from the independent
  reference, across all five wrappers.
* 2.0.1 native: 12/40 query results differ, in MAP and UNION only.
* The explicit direct-equality queries match all 40 cases in each version.
  This is a scoped control, not a general recommendation to replace
  list operators or a universal nested comparison claim.

```python
from interval_membership_receipt import expected
p={"kind":"map",
   "left":[{"key":"k","interval":[0,2,0]}],
   "right":[{"key":"k","interval":[0,0,172800000000]}]}
assert expected(p)=={"has_any":True,"has_all":True}
```

Approved list elements use literal integer month/day/microsecond
components. Wrapper kind and singleton key are part of identity.
Only the declared non-null element subset is supported; empty outer
lists are allowed, but null list elements, arbitrary nested maps, mixed
union/struct shapes and calendar arithmetic are outside this receipt.
No physical interval storage equality or time-zone semantics is inferred.

```sh
python -S -B interval_membership_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```

Observed is an object with two Boolean fields, `has_any` and `has_all`.
Exit 0 match, 1 mismatch, 2 unsupported/unavailable. Independent
approved source is pinned, no source modified, no SQL is executed
by the checker.

Native replay: `python -B -m examples.duckdb_interval_membership_replay`
with DuckDB 1.5.6 or 2.0.1. All data are synthetic and memory-local.
