# The right row count is not the right selection

A boolean filter may preserve the output length and still select the
wrong source rows, bind another column's output, or reorder the result.
The new streaming receipt checks exact fixed-width raw column payloads
against a separately approved source mask and column roster. It does
not allocate a full index or reproduce a large joined result in memory.

## Actual native file controls

Both NumPy 2.3.5 and 2.6.0 produced actual raw output files from one
million invented rows, one common random mask, and three aligned
columns (int64, float64 and int32). The existing bounded shared-index
selector returned 499,357 rows, 9,987,140 output bytes. Its actual outputs
all passed independent streaming bytes verification. Intentional
negative callers then produced three same-length outputs: a rolled
mask with the same population, the wrong same-width column, and
reversed row order. All three differences were detected on both
native versions.

[2.3.5 actual file receipt](raw-mask-delivery-235-observed.json) ·
[2.6.0 actual file receipt](raw-mask-delivery-260-observed.json).

## Review your own raw file delivery

Use separate trusted quiet source and receiver directories. The plan
binds exact basenames, sizes in rows/bytes, and original source SHA-256:

```json
{"rows":3,"mask":{"path":"mask.bin","sha256":"<mask SHA256>"},
 "columns":[{"source":"amount.raw","received":"amount.raw","width":8,"sha256":"<source SHA256>"}]}
```

The mask file must have exactly one byte per source row (0 or 1).
Each source file contains exactly the declared fixed-width bytes per
row, no header, padding or missing-value conversion. The expected
receiver contains only the selected rows in original order. This is
a byte-identity contract; dtype semantics, endianness and schema are
an independently chosen part of how those raw files were created.

```sh
python -S -B raw_mask_delivery_receipt.py approved.json source received --require-plan-sha256 SHA256
python -S -B -m unittest test_raw_mask_delivery_receipt
```

The independent pass reads a block of at most 65,536 rows and one
column at a time, rechecks the exact mask/source digests, selects the
approved row bytes in a scratch block and compares them to the actual
receiver. It reports the first differing **selected-output row**
(zero-based), selected count and expected digest. A missing file or
unavailable candidate stays visible. Exit 0 matches, 1 differs/missing,
2 invalid/unavailable evidence. Source pin mismatches are unavailable.
No file is modified or produced. Empty selected outputs are valid
only when the declared empty file is present.

Scope: ordinary trusted unlinked quiet paths, 5M rows, at most 16
columns, 1–32 bytes per row, 512 MiB source column bytes, 1 MiB plan.
The block bound is not an RSS guarantee; no atomic filesystem snapshot,
CSV/Parquet parser, conversion, or arbitrary row identity inference.
Source mask is reread for each column. No NumPy or third-party
dependencies for the receipt itself.

Optional actual replay:
`python -B raw_mask_delivery_native.py` with the selected NumPy version.
