# Parquet nested filter row identity

Motivation: [Arrow #56512](https://github.com/apache/arrow/issues/56512).
The reporter is interested in an upstream fix; this is separate local
acceptance evidence, not a competing patch.

A tuple field reference denotes a struct path, not a literal dotted
column name. We write ordinary synthetic Parquet files with both, null
parents and children, and explicit row IDs. Six physical layouts (three
row-group sizes, forward and reversed input order) run eight predicate
rosters with three equivalent public reader forms. The expected ID roster
comes from an independent Python pass over source rows, with nulls
excluded for the selected ordinary comparison operators. It is not
derived from any native read.

Each of PyArrow 24.0.0 and 25.0.1 produced 144 reader calls:

| Filter route | Calls | Exact IDs | Errors |
|---|---:|---:|---:|
| Flat list | 48 | 12 | 36 |
| Nested list | 48 | 48 | 0 |
| Expression API | 48 | 48 | 0 |

All flat failures have a tuple as the first predicate field; moving an
ordinary AND clause first yields the intended roster. Literal dotted
column and nested struct field selections produce different expected
IDs. We recommend keeping these identities explicit and checking the
actual output roster, not treating a failed filter as an empty result.
No wrong rows observed among successful cases. This covers only the
selected synthetic conjunctions, not arbitrary predicates or performance.

Run `python -S -B -m unittest test_parquet_nested_filter_replay` for the
independent controls. With either pinned PyArrow version installed,
`python -B parquet_nested_filter_replay.py` regenerates the corresponding
observations.

## Apply to an approved Parquet file

Prepare an independently retained source SHA-256, explicit conjunction
and expected ordered integer row IDs in a pinned JSON plan. For example:

```json
{"source_sha256":"<64 lowercase hex digits>","id_column":"rid","clauses":[{"field":["record","id"],"op":"==","value":1}],"expected_ids":[0,4]}
```

A field array is a struct path; a string such as `"record.id"` is a literal
top-level name. The file reader uses one explicitly nested filter list,
verifies the source and approval digests, and checks exact row ID order,
missing, unexpected and duplicate IDs. Selected integer or string
comparisons and homogeneous membership values are supported, not arbitrary
SQL/expressions. The ID column must be a nonnegative, nonnull int64 in
the observed result. Limit: trusted settled file, 32 MiB source, 100,000
source rows, 1 MiB plan. No source or plan modification.

```sh
python -B parquet_nested_filter_file_review.py source.parquet approved.json --require-approved-sha256 APPROVED_PLAN_SHA256
```

Exit 0 matches, 1 differs, 2 no usable evidence. A valid empty selection
is distinct from a missing field or wrong approval. Native tests use actual
Parquet files with both literal and nested fields, correct empty selection,
same-count wrong order and wrong IDs, stale plan and absent struct field.
