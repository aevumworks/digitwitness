# Preserve row identity when simplifying a SQL filter

Two DuckDB reports describe optimizer recognition of ordinary equality
filters wrapped in [COALESCE #31179](https://github.com/duckdb/duckdb/issues/31179)
and [NULLIF #31180](https://github.com/duckdb/duckdb/issues/31180).
This independent study checks equivalence of selected row IDs, not
a generic SQL optimizer, and records the actual native scan filter
representation.

The narrow approved contract is a materialized signed 32-bit integer
column `x` and unique signed integer row IDs, with explicit
`ORDER BY id`. For filter position only:

- `WHERE COALESCE(x = 1, FALSE)` and `WHERE x = 1` select identical rows.
- `WHERE NULLIF(x, 2) = 1` has the same admission when both constants
  are non-null integers and **distinct**. An equal constant is explicitly
  rejected by this contract.

In both cases NULL or false is not admitted at WHERE. Do not replace
these expressions in a projection: on both tested DuckDB versions the
actual projection control returned `[false, null, null, false]`.
Arbitrary expression trees, volatile functions, implicit casts,
floating-point values, different collations, joins or three-valued
Boolean projection equivalence are outside scope.

## Actual table and Parquet trials

DuckDB 1.5.6 and 2.0.1, in-memory invented tables of 16,384 rows
and ordinary local Parquet copies (row-group target 2,048).
32 paired cases per version: nullable/non-nullable, table/Parquet,
four integer targets and two expressions. Every case compared the
full ordered selected ID roster of two actual native queries against
an independently computed Python predicate: 64 pairs, 128 native
result queries, plus 128 native plan observations.
All selected results matched. The captured EXPLAIN JSON retains the
actual filter text, not timing or inferred row-group counts.
For a Parquet target of 1, both versions emitted an explicit equality
scan filter for the simple form and a COALESCE expression for the
wrapped form. The NULLIF form can become a CASE expression. This is
a filter representation distinction, not direct measurement of
pruned row groups or a speed guarantee.

[1.5.6 capture](predicate-filter-156-observed.json) ·
[2.0.1 capture](predicate-filter-201-observed.json).

## Independently verify your results

```sh
python -S -B try_predicate_filter.py
python -S -B -m unittest test_predicate_filter_receipt
```

The pinned small example contains actual measured native ID lists
that matched byte-for-byte on both versions, plus an explicitly
constructed equal-count ID swap used as a receiver-side control.

```sh
python -S -B predicate_filter_receipt.py plan.json actual.json --plan-sha256 SHA256
```

The independently approved plan contains `kind` (`coalesce_false_eq`
or `nullif_eq`), integer `target`, `excluded` (null for COALESCE,
a distinct integer for NULLIF), and explicit source `rows` with
`id` and integer-or-null `x`. An actual observation contains
`ids` in the chosen ascending ID order. See the
[captured small example](predicate-filter-demo.json). This checks
only the selected identity/order contract, not SQL parser behavior,
runtime execution provenance or arbitrary query equivalence.
Exit 0 matches, 1 differs, 2 unavailable or invalid. Inputs unchanged.

Optional native replay in a disposable environment:
```sh
python -m pip install duckdb==2.0.1
python -B duckdb_filter_predicate_native.py
python -B duckdb_filter_predicate_native.py --demo
```
