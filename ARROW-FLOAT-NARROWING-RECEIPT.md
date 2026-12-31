# Verify float64-to-float32 delivery

A successful "safe" conversion does not prove that a narrower float retains
the approved value. For instance, 16,777,217 is exactly representable in
binary64 but not binary32. Precision matters for financial measurements,
coordinates, numeric model inputs and scientific tables.

## Actual native evidence

[Arrow #56513](https://github.com/apache/arrow/issues/56513) asks whether
the float-to-float conversion should honor `allow_float_truncate=false`.
Our synthetic independent test used versions 25.0.1 and 27.0.0. Each
version converted 18 values under both flag settings, including null,
signed zero, subnormal boundaries, mantissa boundaries, infinities and NaN.
All observed results matched independently computed binary32 rounding.
Eight rows in each version lost exact value; both native flags permitted
them. This is an observed behavior, not a claim that all safe casts have
the same contract.

A seeded stress sweep of 8,192 inputs per flag includes random binary64 bit
patterns and exactly widened binary32 controls, with independent rounding
and canonical loss-index receipts.

Seven actual IPC file controls per version tested default lossless
acceptance, explicitly allowed rounding, incorrect zero sign, renamed
column, wrong destination type, wrong source pin and exact delivery.

## Apply to trusted Arrow IPC files

```sh
python arrow_float_narrowing_receipt.py approved.arrow received.arrow --require-approved-sha256 YOUR_APPROVED_SHA256
```

Both files must be Arrow IPC file containers with one matching named
column, float64 in the approved input and float32 in the received file.
The receipt is ordered and compares native values, not filename or row
counts. By default every value must be preserved; exit 1 detects any
precision loss, wrong output or row/name mismatch. Exit 2 means unavailable,
including wrong source pin or type. Exit 0 means the comparison passed.

Specify `--allow-rounding` only when the receiving contract deliberately
allows binary32 rounding, **including overflow to infinity and underflow
to signed zero**. The receipt still reports precision-loss row indices
and detects incorrect rounding independently. Null and signed zero are
preserved; NaNs are compared as a class, not by bit payload. No tolerance
or implicit float-to-string transformation is performed.

The parser is limited to trusted local IPC inputs, 16 MiB per file and
100,000 rows; these are operational limits, not a security sandbox.
The check is not a general Arrow schema or file-integrity validator.

```sh
python -S -B -m unittest test_arrow_float_narrowing_receipt
python -B arrow_float_narrowing_replay.py
```

Native replay writes temporary files, verifies unchanged inputs and
preserves archived version-specific receipts. Neither the source nor the
receiver is modified by the command.
