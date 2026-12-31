# Sorted insertion index must not depend on physical chunk boundaries

[Arrow #56501](https://github.com/apache/arrow/issues/56501) reports that
a trailing null suffix split across chunks can make search_sorted return
positions past the non-null window. A global logical insertion contract
must not depend on how a sorted column is physically partitioned.

The receipt independently flattens the explicit approved chunk order,
validates sorted exact signed integers and nulls at only the declared
end, and calculates lower or upper bounds in the non-null portion plus
the leading-null offset. Null needles must return null. It rejects
all-null input because this narrow contract requires a nonempty
non-null window.

## Native observations

PyArrow 27.0.0 exposes search_sorted (25.0.1 in our environment does not).
We enumerated all nonempty contiguous chunk partitions of six small
sorted sequences, with repeated values, no nulls, leading or trailing
nulls. Both left and right bounds, ordinary and run-end-encoded arrays,
and independent single-array controls were checked.

| Scope | Native calls | Wrong calls | Wrong positions |
| --- | ---: | ---: | ---: |
| Plain chunked, trailing nulls | 1,092 | 312 | 468 |
| Run-end chunked, trailing nulls | 1,092 | 312 | 468 |
| Other chunked and single-array controls | 2,508 | 0 | 0 |

Across 4,692 actual calls and 31,084 needle positions, 624 calls and
936 positions differ. No null needle was incorrect. These selected
synthetic controls do not estimate production incidence. The exact
same logical values may pass as a single array and fail when split.
The existing upstream issue is not a new finding claim.

```sh
python -B chunk_search_replay.py
python -S -B -m unittest test_chunk_search_receipt -v
```
The first uses PyArrow 27.0.0; the second reviews the pinned native
evidence without PyArrow.

Example approved plan:
```json
{"chunks":[[2,4,null],[null,null]],"needles":[1,2,4,8,null],"side":"left","null_placement":"end"}
```
Expected output: `[0,0,1,2,null]`. The receipt reports changed needle
indices and positions outside the allowed non-null window separately,
plus missing/extra positions and null mismatches.
```sh
python -S -B chunk_search_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```
Exit 0 match, 1 discrepancy, 2 invalid/unavailable evidence. Source,
needle order and side must be independently approved. No real data,
pointer arithmetic or upstream patch is involved.
