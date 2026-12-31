# Null-count uncertainty survives file aggregation

An absent null count is not zero. For an approved roster of flat scalar-column
row groups, known counts contribute their exact value; an unknown count for
N rows contributes the interval [0,N]. The sum gives the tightest possible
interval from these independent metadata facts. It is exact only when the
two endpoints agree (an unknown zero-row group does not add uncertainty).
A downstream consumer must not present an exact count merely because a
particular value lies within that interval.

`python -S -B null_count_interval_receipt.py plan.json actual.json --plan-sha256 SHA`

Plan: ordered list of unique group IDs and `{id,rows,null_count}` entries;
unknown is JSON null, known counts are nonnegative and no larger than rows.
Actual: `{lower,upper,exact}`, with exact null when not proven.
Exit 0 matches the declared metadata contract; 1 differs; 2 invalid evidence.
The roster must be independently approved and complete, not self-reported by
the consumer under review. This is only for flat scalar columns with one
value position per row, not nested/repeated Parquet semantics. No query
execution or pruning is performed.

## Native experiments and limits

Motivated by [Parquet Java #4147](https://github.com/apache/parquet-java/issues/4147)
on unknown null-count aggregation. We did not run or modify Parquet Java.
PyArrow 25.0.1 and 27.0.0 each wrote and fully decoded 144 invented local
Parquet files: 48 three-file rosters with permutations of source nulls,
statistics present/absent and reversed row-group order. The interval covered
the independently decoded truth in all 48 rosters per version; 42 had
insufficient metadata to claim an exact count. An intentionally optimistic
control (sum counts treating missing as zero) produced wrong counts in 26
of 48 rosters. That is a control, not an allegation of a PyArrow defect.
All input files were hash-checked after read-back. Unit tests exhaustively
enumerate the possible null counts of three small independent row groups.

Replay with `python -B null_count_interval_native.py` using either exact
PyArrow version. The programs use only synthetic files in temporary storage.
