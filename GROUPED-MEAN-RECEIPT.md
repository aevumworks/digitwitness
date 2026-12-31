# Verify the mean and its denominator together

[pandas #73332](https://github.com/pandas-dev/pandas/issues/73332)
reports an all-missing group causing `GroupBy.mean(engine="numba")`
to raise rather than return the other results and a missing mean
for that group.

On pandas 3.1.2, NumPy 2.5.5 and Numba 0.68.1, six four-row group
layouts (including missing keys), sixteen missing-value masks, both
`dropna` and `sort` settings produced 384 cases. An independent
integer total and contributor count define the expected mean.

| Actual computation | Matched | Raised |
|---|---:|---:|
| Cython mean | 384 | 0 |
| Numba mean | 192 | 192 |
| Numba sum divided by nonzero count | 384 | 0 |

All 192 exceptions occurred when at least one group had zero valid
contributors. The explicit control masks zero denominators and uses
actual group totals and counts, not an invented replacement value.
This is evidence for small exact integral inputs, not a general
precision or speed comparison for arbitrary floating-point data.

The existing grouped integer receipt optionally accepts the extra
column `amount_mean_f64`. The approved source CSV remains unchanged:
literal string group keys and canonical integer values or the explicit
null token `\N`. Choose the input rows under your own group/key
inclusion policy before pinning the source.

Example source:
```csv
group,amount
A,1
A,0
A,0
B,\N
C,0
```

Summary:
```csv
group,row_count,value_count,amount_sum,amount_mean_f64
A,3,3,1,0x1.5555555555555p-2
B,1,0,\N,\N
C,1,1,0,0x0.0p+0
```

```sh
python -S -B grouped_integer_receipt.py approved.csv summary.csv --require-source-sha256 APPROVED_SHA256 --include-mean
```

The receipt independently computes exact rational total/count, rounds
to binary64 and compares its canonical Python `float.hex()` string.
It requires positive zero for an exact zero rational and null for zero
contributors. It intentionally does not accept an approximate decimal
or a tolerance; choose this profile only if that is your delivery
contract. The original schema and default behavior are unchanged.
Exit 0 matches, 1 differs, 2 unavailable or invalid evidence. Neither
file is modified. No group labels or member values are printed.

Native replay:
```sh
python -m pip install pandas==3.1.2 numpy==2.5.5 numba==0.68.1 llvmlite==0.50.0
python -B -m examples.pandas_group_mean_replay
```

The actual Cython and explicit sum/count results both passed all 768
receipt comparisons. All 768 removed-group and 768 changed-mean-state
controls were rejected. These are synthetic local tests; no upstream
claim of support is made.

## Exact counts and totals do not guarantee the reported mean

An additional cross-version study uses 96 groups of 2–4 signed int64
values near powers of two (52, 53, 54 and 60). Every group sum fits
int64. Each version produces three actual mean routes, checked
against the same independent rational receipt.

| Version | Native mean | Exact integer sum divided by count | Rational reference |
|---|---:|---:|---:|
| pandas 2.2.3 / NumPy 2.3.5 | 96/96 | 96/96 | 96/96 |
| pandas 3.1.2 / NumPy 2.5.5 | 90/96 | 96/96 | 96/96 |

For example, the four consecutive integers starting at 9007199254740992
have exact rational mean 9007199254740993.5, rounded to binary64
`0x1.0000000000001p+53`. The pandas 3.1.2 native mean reports
`0x1.0000000000000p+53` instead. All six differing receipts report the
mean field alone; contributor count and integer totals were correct.
The explicit sum/count control is not recommended when a sum can
overflow int64; in that case use exact integer accumulation.

```sh
python -B -m examples.pandas_group_mean_precision
```

Both pinned runtime pairs run independently in CI. Output contains
the synthetic failing groups and exact binary64 representations,
not real customer data. This documents tested cases, not a general
accuracy guarantee or an upstream root-cause diagnosis.

[Masked mean denominator receipt](MASKED-MEAN-RECEIPT.md) independently checks exact returned counts and composition of partial means.
