# Filtered SQL ROWS count equivalence

A performance rewrite must preserve NULL handling and empty windows. For
already-materialized, deterministic value and Boolean predicate columns,
the following forms should produce the same integer count:

```sql
count(v) FILTER (WHERE flag) OVER w
count(*) FILTER (WHERE flag AND v IS NOT NULL) OVER w
coalesce(sum(CASE WHEN flag AND v IS NOT NULL THEN 1 ELSE 0 END) OVER w,0)::BIGINT
```

Here `w` must be the same explicit window for all three expressions.
`coalesce` handles empty windows (count returns zero, sum returns NULL).
This is not a general rewrite of arbitrary SQL, volatile expressions,
distinct counts, or RANGE/GROUPS frames.

The independent Python prefix-count oracle covers bounded deterministic
`ROWS` frames with explicit partition and total order keys. Compare the
complete ordered output, not only the last/max result.

[DuckDB issue #31150](https://github.com/duckdb/duckdb/issues/31150) reports
a performance regression in filtered window counts. This separate
experiment performs correctness verification; it is not a patch or a
claim about every query. On DuckDB 1.5.6 and 2.0.1, six frames on 60 invented
rows each (including nullable values, three-valued flags, empty windows,
partitions and tied keys with unique tie-break ids) produced identical
full row results for the three expressions and the independent oracle:
720 native rows, 2,160 returned count values. The benchmark script
separately reports local single-threaded timings on synthetic ranges;
timings are observations rather than CI thresholds.

```sh
python -B duckdb_filtered_rows_replay.py
python -B duckdb_filtered_window_benchmark.py
python -S -B -m unittest test_filtered_rows_count
```
