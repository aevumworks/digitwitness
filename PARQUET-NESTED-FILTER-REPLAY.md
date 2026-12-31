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
