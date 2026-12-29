# A right-only semijoin must not duplicate or lose left row identities

[DuckDB issue #30942](https://github.com/duckdb/duckdb/issues/30942) reports
a 2.0 regression involving a right-only SEMI JOIN followed by a later join
and filter. We independently ran the actual Python client with six small
in-memory tables (including an empty table and nullable right predicates),
four right-only predicates and four query variants. The left primary ID
is unique/non-null; its later one-to-one left join and identity filter
preserve the independently approved roster.

* DuckDB 1.5.6: all 96 queries match.
* DuckDB 2.0.1 default: six of 24 queries differ, with 42 extra row
  occurrences and five missing occurrences summed across those trials.
* Each isolated control (statistics propagation disabled, join order
  disabled, and an explicit correlated-free EXISTS rewrite) matches all
  24 cases in 2.0.1. This is a scoped control, not a blanket optimizer
  recommendation or proof for arbitrary joins.

The independent receipt compares the bag of accepted source identities.
SQL UNKNOWN is not TRUE, and a matching right side permits each eligible
left row once; multiplying it by the number of matching right rows is wrong.

```python
from semi_join_receipt import expected,review
plan={"left_ids":["r1","r2"],"right_truth":[False,None,True,True]}
assert expected(plan)==["r1","r2"]
assert not review(plan,["r1","r1","r2","r2"])["matched"]
```

Only right-only predicates with an independently prepared unique eligible
left roster and the complete right truth roster are supported. No join
parser, arbitrary SQL evaluation, left-to-right correlation, NULL equality
inference, or order requirement is implied. Unknown right values are
represented by JSON null. Do not deduplicate an observed incorrect result
to make it pass; missing/extra occurrences are reported separately.

```sh
python -S -B semi_join_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```

Observed is a JSON array of actual row identities. Exit 0 matching
multiplicity, 1 differs, 2 evidence unavailable/invalid. The report does not
expose identities or modify a database.

Replay with `python -B -m examples.duckdb_semi_join_replay` in an isolated
Python environment containing duckdb==1.5.6 or duckdb==2.0.1.
Only fictional temporary in-memory tables are used.

## Check conservation without knowing each predicate answer

For independently approved distinct eligible left IDs, the combined
SEMI and ANTI outputs should retain each identity exactly once. This
counts duplicates and overlap rather than deduplicating the result.

```sh
python -S -B semi_partition_receipt.py left-roster.json observed.json --plan-sha256 APPROVED_SHA256
```

Plan: `{"left_ids":["r1","r2"]}`. Observed:
`{"semi":["r1"],"anti":["r2"]}`. Both outputs must refer to the same
snapshot and eligible left scope. The invariant does not prove correct
routing: swapped groups can still conserve the roster. Use the separate
predicate-aware receipt when truth evidence exists.

24 native query pairs per mode and version (192 total SQL executions)
reproduced all six default 2.0.1 errors, with 42 extra and five missing
occurrences. All older-version and EXISTS/NOT EXISTS controls conserve
the source roster. No data is updated. Replay:
`python -B -m examples.duckdb_semi_partition_replay`.
