# Exact integer SUM after a scalar constant-predicate left join

[DuckDB #31182](https://github.com/duckdb/duckdb/issues/31182)
reports a conversion error on a small integer aggregate, a left join
and ORDER BY. We tested 256 actual local SQL executions, across
DuckDB 1.5.6 and 2.0.1, eight independent synthetic rosters,
four filter thresholds, direct versus prepared execution, and
with/without a redundant scalar-result ORDER BY.

| Native version | With ORDER BY | Without ORDER BY |
|---|---:|---:|
| 1.5.6 | 64/64 exact | 64/64 exact |
| 2.0.1 | 56/64 exact, 8 conversion errors | 64/64 exact |

The 2.0.1 errors affected both prepared and bound/direct execution,
on totals 141 or 257. Removing ORDER BY is a known-positive control
only for this **single scalar result without grouping or windowing**,
not an arbitrary SQL rewrite. Empty qualified sources return SQL NULL,
not zero; duplicate matching right rows multiply each eligible left
row's contribution. No actual incorrect returned integer was observed.

```sql
SELECT SUM(a.i) FROM t a LEFT JOIN t b ON b.i=0 WHERE a.i > $1
```

[Recorded 1.5.6](duckdb-scalar-join-156-observed.json) ·
[Recorded 2.0.1](duckdb-scalar-join-201-observed.json).

## Use the no-install receipt for your own independently approved inputs

For the precise contract `SUM(left.value)` with `LEFT JOIN right ON
right.value = right_equals`, `WHERE left.value > filter_gt` (no other
clauses), save an independently approved JSON plan:

```json
{"left":[70,71],"right":[],"filter_gt":0,"right_equals":0}
```

The plan uses bounded nullable int32 values and exact int32 predicates.
A receiver returns `{"status":"ok","sum":141}`, or explicit
`{"status":"error"}` / `{"status":"unavailable"}`. The sum must be
an exact integer or JSON null, not a floating approximation or boolean.
Pass the separately retained plan digest:

```sh
python -S -B scalar_join_sum_receipt.py approved.json observed.json --require-plan-sha256 SHA256
python -S -B -m unittest test_scalar_join_sum_receipt
```

The reviewer derives qualifying left count, exact matching right count,
expected joined row count and exact nullable sum in linear scans,
without materializing the cross product. Empty/right-missing rows
and true zero sums are separate from producer errors. Exit 0 matches,
1 differs or producer error, 2 unavailable/invalid. No database or source
file is modified; the user must independently capture actual output.
This is a narrow explicit aggregation contract, not an SQL parser,
optimizer, group-by verifier, or proof of query provenance.

Independent tests compare 600 seeded small cases to an actual
materialized Python left-join oracle. A large 100,000 × 100,000 approved
roster implies 10 billion joined rows with no join materialization.
Reproduce native versions in separate environments with
`python -B duckdb_scalar_join_sum_replay.py`. A matching sum alone
does not establish row identity; use the existing pair receipts for that.
