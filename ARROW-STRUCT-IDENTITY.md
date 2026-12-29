# A struct conversion can discard fields or round nullable integer values

[Apache Arrow #56432](https://github.com/apache/arrow/issues/56432)
reports truncation of struct field names at embedded NUL when converting
to NumPy/pandas. We reproduced that behavior independently with three
actual PyArrow releases, and distinguished exact-name loss from a separate
nullable-int64 projection loss.

For a flat signed int64 StructArray, project independently by field
ordinal, retain the exact Unicode names, and apply the parent's validity
bitmap. This avoids routing through the affected struct-to-dictionary
conversion and preserves actual integer values rather than passing through
binary64. The pure Python checker refuses duplicate exact field names,
non-int64 values, malformed rosters and out-of-budget inputs.

```python
from arrow_struct_identity import from_arrow, assess
# array is a flat Arrow StructArray of nullable signed int64 children
rows = from_arrow(array)
receipt = assess(rows, array.to_numpy(zero_copy_only=False).tolist())
```

This is a small explicit identity contract, not a general Arrow conversion
replacement. It deliberately distinguishes integer and float output types
even when their mathematical values agree. It permits Unicode names,
including empty names and NUL, without normalizing them. It does not
claim every downstream store accepts these names; validate any target
format separately. It is not a performance optimization.

## Measured native conversions

Seven exact field-name layouts, three parent validity masks and three
child data patterns (small, nullable, extreme int64) make 63 arrays
with four rows each. Each release performs five conversions per array.
The independent source roster is created before constructing the Arrow
array; the positional conversion enumerates children by field ordinal
and separately applies parent validity.

| Conversion path (per release) | Arrays | Exact matches | Field identity rows lost | Value/null discrepancy rows | Type-only rows |
| --- | ---: | ---: | ---: | ---: | ---: |
| Arrow to_pylist | 63 | 63 | 0 | 0 | 0 |
| NumPy to_numpy | 63 | 27 | 90 | 10 | 4 |
| NumPy asarray | 63 | 27 | 90 | 10 | 4 |
| pandas to_pandas | 63 | 27 | 90 | 10 | 4 |
| Positional projection | 63 | 63 | 0 | 0 | 0 |

All three versions (22.0.0, 25.0.1, 27.0.0) yielded the same
counts on NumPy 2.3.5/pandas 2.2.3. In 945 conversion calls across the
versions, 324 whole-array conversion results differ in the three
affected paths. Among those three paths there are 810 field-identity
row discrepancies, 90 value/null discrepancies and 36 type-only
discrepancies across versions. These count distinct route/row trials,
not unique affected source rows. An example with ordinary field names
and one nullable int64 child turns 9007199254740993 into
9007199254740992.0. No upstream change is submitted.

```sh
python -m pip install pyarrow==27.0.0 numpy==2.3.5 pandas==2.2.3
python -B examples/arrow-struct-identity-replay.py
python -S -B -m unittest test_arrow_struct_identity
```

Captured reports: [22.0.0](examples/arrow-struct-22.0.0.json),
[25.0.1](examples/arrow-struct-25.0.1.json),
[27.0.0](examples/arrow-struct-27.0.0.json). These are synthetic
data transformations, not a universal Arrow or pandas guarantee.

## Review saved rows without installing Arrow

```sh
python -S -B try_arrow_struct_identity.py
```

This actual command-line demo uses four named struct cases captured through
five real conversion paths on each of the three releases. The captured
bundles are byte-identical. Per release, all 20 conversions return data;
six (three NUL-name and three nullable-int64 paths) fail the exact
identity contract. Fourteen match. The demo also applies seven
negative controls, for 27 actual CLI decisions: 14 matches, eight
mismatches, five unavailable. It rejects a value change, a float
masquerading as an int, wrong row order, truncation, stale/unapproved
plan and duplicated JSON keys.

For your own captured data, independently approve the source row IDs,
exact field names, signed int64 columns and parent validity before
conversion. The candidate includes the exact plan SHA-256 and named rows.
See schema examples in the [native capture bundle](examples/arrow-struct-captured.json).

```sh
python -S -B arrow_struct_review.py plan.json candidate.json --require-plan-sha256 APPROVED_PLAN_SHA256
```

The CLI compares named row identity and order, exact field names,
integer values and null/type distinctions. Decimal tokens in captured
JSON are compared as their literal mathematical decimal values, not
converted to binary64 again. Thus a float-origin token can never be
silently accepted as an exact integer simply because both round to the
same float. The command reports affected row IDs and discrepancy kinds,
not row contents, and never writes the input files. Exit 0 match, 1
difference, 2 invalid/unavailable. This narrow JSON profile does not
verify arbitrary Arrow nested structs, authenticate captures or sanitize
downstream formats. Inputs are limited to 2 MiB and the source-vector
bounds described above. Avoid JavaScript JSON number conversion for
plans containing large integers unless exact preservation is guaranteed.

Recreate the native bundle using
`python -B examples/arrow-struct-capture.py` in any pinned environment.
