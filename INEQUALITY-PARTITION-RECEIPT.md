# Reduce a monotone SQL SEMI/ANTI join without losing null-bearing rows

[DuckDB #31013](https://github.com/duckdb/duckdb/issues/31013) proposes
reducing an inequality join to a scalar extremum. This independent
replay checks all four integer inequalities, NULL, empty/all-NULL right
inputs, repeated values with distinct left IDs, and signed 64-bit bounds.
For each left row, a SEMI join admits it only if at least one comparison
is TRUE; an ANTI join is the complement. Consequently `<`/`<=` need
only the maximum non-null right value and `>`/`>=` the minimum. The
predicate must be tested with `IS TRUE` or `IS NOT TRUE`, respectively.
A SQL `NOT` alone is **not** the complement under three-valued logic.

On actual DuckDB 1.4.4 and 2.0.1, each version executes 88 right scenarios
× 4 comparisons × 3 paired output methods = 1,056 comparisons. All 352
native join pairs and 352 extrema pairs match an independent nested
existence oracle. All 352 naive `NOT` controls fail in this fixture
because the left roster contains a null; the empty-right example loses
all seven anti rows. The exact receipt checks each partition's original
row IDs and multiplicities, not just the combined count. The independent
reference uses O(left + right) work and a single extremum, with no sort.
No claim is made for compound predicates, correlated filters, floating
NaN, arbitrary types or nonmonotone comparisons.

```sql
SELECT l.id FROM l WHERE (l.v < (SELECT max(v) FROM r)) IS NOT TRUE;
```

The replay uses in-memory synthetic tables only. Run:

```sh
python -S -B -m unittest test_inequality_partition_receipt
python -B duckdb_inequality_replay.py  # requires the corresponding DuckDB
python -B duckdb_inequality_benchmark.py  # local timings, no CI threshold
```

The separately captured local DuckDB 2.0.1 timing uses one thread,
1,000,001 left and 100,001 right rows including nulls, five measured
calls per method after warm-up, alternating order. Both return 990,002
anti rows. See `inequality-benchmark-201-local.json` for raw timings and
actual physical operator names. That timing is workload- and
machine-specific, not a universal speed-up claim.

## Verify a real pair of output rosters offline

Use independently approved source values and IDs, not only the combined
partition roster. The JSON plan is e.g.

```json
{"op":"<","left":[{"id":"r0","value":null},{"id":"r1","value":0}],"right":[1]}
```

Retain its SHA-256 before running the SQL producer. The observed JSON
contains `plan_sha256`, `semi` and `anti` (lists of actual IDs). Then run:

```sh
python -S -B inequality_partition_receipt.py plan.json observed.json --require-plan-sha256 APPROVED_SHA256
```

Exit 0 = exact pair (order irrelevant), 1 = wrong membership or
multiplicity, 2 = invalid/unavailable. Duplicate plan fields, stale plan
bindings, nonfinite and non-integer keys are rejected. The tool never
executes SQL or recalls private inputs; its receipt exposes counts/digests,
not source IDs or values. The caller supplies the trustworthy approved
roster, not an authenticated execution proof.

`python -B duckdb_inequality_cli_replay.py` captures 32 actual SQL pairs per
version and exercises 36 CLI decisions, including four invalid/mismatch
controls. All eight native and eight reduced pairs per version pass.
In four additional cases, replacing the left NULL with zero produces a
complete disjoint partition that passes the coverage-only receipt but
fails the predicate-aware receipt. Native `<` with right `[-1,1,NULL]`
keeps the null row in anti, whereas the coalesced alternative incorrectly
moves it to semi. No row is lost from the union, so a count/coverage
check alone cannot establish correctness.
