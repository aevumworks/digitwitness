# Add nullable integer frames without promoting values or wrapping sums

The [native alignment receipt](NULLABLE-ADD-RECEIPT.md) showed precision
loss in non-overlapping nullable integer columns. If the original
DataFrames are still available, use the opt-in exact adapter rather than
casting a rounded sum back to an integer.

```python
from nullable_add_exact import add_nullable_exact
result = add_nullable_exact(left, right, dtype="Int64")
```

The selected dtype must be Int64 or UInt64, homogeneous in both inputs,
with unique string row and column labels. Outer alignment uses sorted
labels, one missing operand is zero, and both missing stays null.
Every sum uses Python integers with explicit bounds before constructing
the result's nullable array. Overflow rejects the operation rather than
wrapping or silently saturating. The returned frame omits axis metadata;
no support is promised for MultiIndex, mixed dtypes, other fill values,
larger output rosters (over 100,000 cells), or arbitrary Pandas arithmetic.

For Pandas 2.2.3 and 3.1.2, each of the 18 real previous alignment cases
passed independent numeric/dtype acceptance. Three native boundary
overflows wrapped (both signed directions and unsigned maximum);
the adapter refused them, while three adjacent in-range controls matched.
Three invalid input shapes/dtypes per release were also refused. Source
frames were unchanged.

```sh
python -S -B -m unittest test_nullable_add_exact_evidence
python nullable_add_exact_native.py
```

A separate 5000-row × 20-column (100,000-cell) real alignment stress case
uses partially overlapping source rosters, large odd integers and
deterministic missing values. Every output cell is compared to its
independent Python formula after reading the actual stored scalar.
The native operation has 18,294 cell-value deviations per release; the
exact adapter has zero in both releases.
This is a correctness stress test, not a speed claim.
