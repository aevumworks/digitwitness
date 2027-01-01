# Verify reader-reported Parquet pruning and unchanged aggregates separately

[Polars issue 31950](https://github.com/pola-rs/polars/issues/31950) reports
that a HAVING predicate on a grouping key blocks scan predicate pushdown.
A predicate using only the grouping key can be applied before aggregation,
but this is not a general SQL rewrite. Do not move aggregate predicates,
predicates involving non-grouped columns, or arbitrary expressions into
WHERE without an independent equivalence argument.

## Native local reader evidence

Polars 1.44.2 and 2.2.0, invented 5,000-row Parquet files with five row
groups of 1,000 rows and statistics. Three layouts: group-key sorted,
mixed keys across all groups, and one null-key group. Four threshold
values (0,2,4,5). Compare SQL group-key HAVING and same key predicate
WHERE before GROUP BY, aggregating COUNT and SUM. All returned outputs
are independently verified against exact Python filtered group counts and
sums. One local scan per fresh query subprocess; no cloud storage or
production benchmark.

* 2.2.0: all 24 queries returned exact results. HAVING reader diagnostic
  counts total 60/60 candidate groups across 12 scans. WHERE reads 36/60
  (40% fewer reader-reported groups in this particular matrix).
  In sorted data, cutoff 4 changes 5 groups to 1; in mixed data it still
  reads 5. Nullable statistics also leave a group to read at cutoff 5.
* 1.44.2: all 12 WHERE queries return exact results and reader counts;
  all 12 HAVING queries fail with InvalidOperationError rather than produce
  a comparable result. No speedup claim for error cases.

The receipt reads the actual single-scan verbose log with an independently
supplied total row-group count. It distinguishes explicit predicate pushdown
counts and deferred cached-read counts. Missing, ambiguous or contradictory
observations are unavailable, not an inferred zero or success. Caller must
confirm the log corresponds to one scan. Counts are reader diagnostics,
not physical bytes read, cache misses, storage costs or elapsed times.
A logical plan alone is insufficient.

```sh
python -S -B parquet_pruning_receipt.py verbose.log --total-row-groups 5
python -m pip install polars==2.2.0
python -B polars_having_native.py
python -S -B -m unittest test_parquet_pruning_receipt
```

Actual observations: [1.44.2](polars-having-1442-observed.json),
[2.2.0](polars-having-220-observed.json). No upstream patch or general SQL
optimization contract is claimed.
