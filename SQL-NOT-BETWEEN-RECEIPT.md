# NOT BETWEEN after DELETE: preserve the UNKNOWN state

[DuckDB #31015](https://github.com/duckdb/duckdb/issues/31015) reports a
predicate returning different counts in WHERE and CASE after a DELETE.
We independently replayed the actual DuckDB 1.4.3 and 1.4.4 engines:
three fictional tables, every row ordering, before and after a local
DELETE, three bound arrangements. There are 108 cases per version
and four SQL result checks per case (864 actual query results).

| SQL check | 1.4.3 mismatches | 1.4.4 mismatches |
|---|---:|---:|
| WHERE count | 0 | 0 |
| CASE count | 6 | 0 |
| explicit OR CASE count | 0 | 0 |
| projected three-valued row membership | 6 | 0 |

All six native CASE errors are after the DELETE in the old version.
The later version matches all tested cases; the explicit OR control
also matches this matrix. No general optimizer-correctness claim or
unverified assumption that a rewrite repairs every possible query.

The independent reference receives the approved, **already evaluated**
signed-int64-or-NULL operands for each unique logical row ID.
`value NOT BETWEEN lower AND upper` is true if either strict
comparison is true, false if both comparisons are false, and
otherwise UNKNOWN. Equal total row counts or equal true counts can
still hide different memberships. The receipt compares all three
disjoint ID partitions.

```sh
python -S -B -m sql_not_between_receipt approved.json observed.json --require-approved-sha256 APPROVED_HEX
```

Approved JSON is an array of `{"id":"row","value":0,"lower":1,"upper":null}`
records. Observed JSON is an object declaring exact row ID lists
for `true`, `false`, `unknown`. The command checks the pinned source
roster and semantic partitions without executing SQL; 0 matches,
1 differs, 2 unavailable. It does not prove that supplied operands
are faithfully extracted, nor certify arbitrary SQL. Use a caller-chosen
stable logical ID and the same verified snapshot, not mutable row offsets.

Native replay: `python -B duckdb_not_between_replay.py` with either
pinned DuckDB version. Only in-memory fictional tables are modified.
