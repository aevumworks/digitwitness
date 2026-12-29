# Boolean change is not numeric subtraction

[pandas #73330](https://github.com/pandas-dev/pandas/issues/73330)
describes GroupBy.diff using subtraction instead of boolean XOR.
We replayed pandas 2.2.3 and 3.1.2, NumPy 2.3.5: 5,820 calls in
total, exhaustively enumerating four-row boolean and nullable-boolean
vectors, three group layouts, five positive/zero/negative lags,
and native versus explicit XOR-with-group-shift.

In each version 48/240 ordinary bool native calls raise, 128 return
different typed results, and 64 match; all 1,215 nullable Boolean
native calls raise. All 1,455 explicit XOR/shift controls match per
version, including null propagation. Numeric +/-1 or 0 is deliberately
not accepted as a true/false value even if Python considers them equal.

The stdlib reference defines within-group lag/lead by original order,
null result if either operand is missing or unavailable, XOR otherwise.
It preserves unique row identity and checks the observed roster.
Group keys in this reference are explicit nonempty strings; nullable
group keys, arbitrary comparison types, pandas fill semantics and
distributed ordering are not covered.

```sh
python -S -B -m unittest test_grouped_boolean_diff_receipt
python -m pip install pandas==3.1.2 numpy==2.3.5
python -B grouped_boolean_diff_replay.py
```

For the explicit producer control: cast to nullable Boolean, shift within
the same groups and XOR with the original. A changed source row order
changes this contract; select and retain the intended order independently.
