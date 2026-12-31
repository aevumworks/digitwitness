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

## Verified non-null window adapter, without combining native chunks

For an independently approved non-null window, the native workaround is
to slice that logical window, search the trimmed array and add back the
leading-null offset for non-null positions. The bounded
`chunk_search_window.approved_window_search(values, plan)` adapter
verifies the actual Arrow int64 or run-end int64 logical values against
the approved plan before deriving the window and verifies the result
against the independent receipt. A different chunk partition is permitted;
different logical values are rejected. The adapter does not infer a
window from potentially incomplete encoded null-count metadata.

We ran the original and trimmed native paths on 8,736 cases with leading
or trailing nulls, ordinary and run-end encoded values, all contiguous
partitions plus inserted empty chunks, and both sides.
The direct path has 1,248 wrong calls and 1,872 wrong needle positions;
the trimmed path has none among 58,240 positions. The trimmed logical
values matched the independently approved valid window every time.
Every nonempty native buffer reference in the trimmed arrays was also
present in the original arrays (address equality checked locally; no
addresses retained). No combine_chunks call was needed.

This is evidence of reused native input buffers for these controls,
**not** a promise of an allocation-free overall workflow: validation
materializes bounded logical Python slices (see the memory experiment below), and search creates results.
The native adapter refuses a different logical source or incorrect
trimmed result; the caller must independently approve the original plan.

```sh
python -B chunk_search_window_replay.py
python -S -B -m unittest test_chunk_search_window -v
python -B -m unittest chunk_search_window_native_checks -v
```

The [native window evidence](chunk-search-window-2700-observed.json)
retains the measured counts and selected direct/trimmed observations.

## Validate one logical window with lower scratch memory

The receipt validates signed integer values, sortedness and the declared
null end while traversing the approved chunks once. It retains only
the sorted non-null values for its binary search; it no longer constructs
an additional fully flattened array or a reconstructed null-suffix
comparison array. No source or result contract changed.

The exhaustive before/after oracle checked 20,000 small chunk policies,
including invalid value types, order and null placement, empty chunks,
both search sides. The existing native PyArrow 27.0.0 plain/run-end and
trimmed-window experiments were independently rerun: all 4,692 and
8,736 call summaries and saved observations were identical.

In a local five-run median benchmark over 100,000 approved values
(80,000 integers, 20,000 nulls, 4,002 needles), traced peak Python
allocations decreased from 2,472,904 to about 873,000 bytes (about 65%).
Three measured groups ran faster; one was slower. This is bounded
receipt scratch memory, not total process RSS or a guarantee of
speedup; no timing value is asserted in CI.

```sh
python -S -B -m unittest test_chunk_search_memory
python -S -B chunk_search_memory_replay.py
```

### Bound native source validation scratch memory

The verified native adapter now compares logical values in slices of at
most 4,096 positions against a streaming iterator over the approved
plan. This avoids materializing both the complete Arrow logical Python
list and flattened approved values. The source is still checked
elementwise before the trimmed native search. Array slicing works
across different physical chunking, including run-end encoding;
no native chunks are combined. This validates trusted ordinary
supported arrays only, not arbitrary file integrity.

A local 100,000-row PyArrow 27.0.0 benchmark (80,000 sorted integers,
20,000 leading or trailing nulls, 5,001 needles) compared previous and
new complete validated search paths for plain and run-end chunks.
All four results and trimmed logical arrays matched. Median traced
Python peak allocations across three runs dropped from 4,430,652–
4,462,972 bytes to 881,620–913,908 bytes (about 79–80%); runtime
was mixed. This is Python allocation tracking, not total RSS or native
Arrow pool allocation. Native boundary controls also reject modified
values on both sides of a validation block and near the end of the
logical source.

```sh
python -B -m unittest chunk_search_window_native_checks
python -B chunk_search_window_memory_replay.py
```

No CI requirement asserts a timing or memory threshold; the benchmark
requires the returned native arrays and insertion indices to match.
