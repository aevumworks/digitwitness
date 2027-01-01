# Global numeric extrema: preserve position, label and value

A label is not necessarily a unique coordinate. A report should identify the position as well as the label, dimension order and numeric value. This read-only receipt checks a delivered selection against a separately approved flat C-order source snapshot. It uses only Python's standard library; `null` means missing, `"+inf"` and `"-inf"` are explicit signed infinities. Equal extrema select the first valid position in declared dimension order. All-missing/empty arrays return null. The bounded contract supports up to 200,000 elements, eight unique named dimensions, explicit integer/string coordinates, binary64 or integer values. It does not validate lazy storage, coordinate indexes, signed zero bits, or general missing-value policies.

```sh
python -S extreme_coordinate_receipt.py examples/extreme-coordinate/plan.json examples/extreme-coordinate/delivered.json --plan-sha256 f06ff092e5582c427da684407674265482d88459dccdfa14768307bda14642c3
```

The actual delivered example passes; substituting `wrong-position.json` fails three cases. Keep the source digest separate from the delivered result.

## Native evidence

[Public xarray report #12252](https://github.com/pydata/xarray/issues/12252): 30 real calls on 2026.9.0 threw for multidimensional `idxmin(...)` or `idxmax(...)`. 2026.12.0 returned results in all 30, but two signed-infinity/NaN boundary cases returned the missing location rather than the valid infinity. Eight finite repeated-label cases have two possible matching positions; this is label ambiguity, not a library defect.

The optional `extreme_coordinate_xarray.locate(array, mode)` adapter selects only valid entries in an eager NumPy-backed array (real dtype <=64 bits), retaining both index and label, and passed all 60 actual comparisons across the two versions. No input is modified. It explicitly avoids a NaN-to-infinity false tie. Reproduce using `python extreme_coordinate_native.py capture.json` with the pinned native dependencies in CI. The receipt independently checks the adapter result; native label-only output is not considered a complete receipt.
