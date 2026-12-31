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

## Measured comparison and confirmation

The first local run tested three expressions at 25k/50k/100k rows. It records
median wall time from three queries, not a hardware-independent threshold.
The second run warmed both count-value and sum-case expressions, alternated
the query order, measured three aggregate queries each, then fetched and
compared **every one of the 100,000 rows** separately. It was performed on a
Linux x86_64 cloud execution environment with Python 3.12.16 and DuckDB
`threads=1`; host contention and exact CPU identity were not controlled.

| DuckDB | First 100k: count-value / sum-case | Alternating repeat: count-value / sum-case |
|---|---:|---:|
| 1.5.6 | 0.0204 s / 0.0340 s | 0.0322 s / 0.0412 s |
| 2.0.1 | 5.3972 s / 0.0661 s | 3.1965 s / 0.0235 s |

In this particular cumulative ROWS fixture, the alternative sum expression
was about 82× and 136× faster on 2.0.1 in the respective runs, but slower on
1.5.6. In the first run, count-star FILTER remained slow with this explicit
ROWS frame on both tested versions; it is not an unconditional performance
recommendation. All four full 100k vectors in the alternating repeat matched
the independent row/count oracle exactly and had the same SHA-256 digest.

See the four versioned `duckdb-filtered-window-*-benchmark.json` and
`duckdb-filtered-window-*-confirm.json` captures, including raw repeat times
and full-vector hashes for the confirmation. Re-run:
```sh
python -B duckdb_filtered_window_confirm.py
```

## Default RANGE and peer groups

Do not replace a window frame while changing its aggregate. The default
cumulative `ORDER BY k` frame in these DuckDB queries includes all equal-key
peers; the explicit `ROWS ... CURRENT ROW` case with deterministic tie-break
`id` may not. The separate `filtered_range_count.prefix_counts` oracle
implements one integer-or-NULL key, explicit ascending/descending and
NULLS FIRST/LAST, for cumulative RANGE only.

Both native DuckDB versions were tested on 60 rows with tied keys, NULL
keys, NULL values and predicates, across four direction/NULL orderings.
For each ordering, all three expressions agreed with the independent oracle
under both default and explicit RANGE (2,880 complete returned counts total).
In each ordering, 22 rows differed from the deterministic ROWS comparator.
This is a frame-semantics distinction, not an engine error. The earlier
performance measurements apply to explicit ROWS only.

```sh
python -B duckdb_filtered_range_replay.py
python -S -B -m unittest test_filtered_range_count
```
