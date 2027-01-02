# Nullable integer addition: align columns without silently rounding values

Pandas [#65805](https://github.com/pandas-dev/pandas/issues/65805)
reports that non-overlapping columns may become nullable floats during
`DataFrame.add(fill_value=0)`. Two actual versions, 2.2.3 and 3.1.2,
each ran 18 tiny fictional tables: Int64/UInt64, three integer scales,
shared/disjoint/mixed columns with unequal row rosters. Per version
12 results failed the declared nullable integer dtype; 24 delivered
cell values were also numerically wrong above the exact binary64 integer
range. Independently computed exact Python integer sums followed by
explicit nullable integer construction matched all controls.

The receipt separately checks sorted row/column membership, missing values,
exact integer numeric value and declared dtype from an explicit source
pair. Both-missing is null, one missing uses zero. No native overflow
behavior is endorsed; the tested constructed sums fit their intended
64-bit types. This is an acceptance check for trusted ordinary data,
not a general Pandas arithmetic replacement.

```sh
python -S -B -m unittest test_nullable_add_receipt
python nullable_add_native.py
python nullable_add_receipt.py approved.json capture.json --sha256 APPROVED_SHA
```

Plan keys: left/right maps of row IDs to column values (integers or null),
and dtype Int64/UInt64. Capture is a list of row/column/value/dtype
records; value is an exact decimal string or null.
