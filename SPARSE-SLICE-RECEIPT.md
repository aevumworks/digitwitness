# Sparse slice projection without allocating a dense index

[Pandas #73359](https://github.com/pandas-dev/pandas/issues/73359)
describes the memory cost of strided SparseArray slicing. This independent
experiment preserves the original stored positions and values, including
explicitly stored fill values, not just the dense logical values.

`project(length, sorted_positions, slice)` computes a result length and
pairs of (destination position, source stored ordinal). Python normalizes
slice bounds; binary search bounds the stored span and congruence filters
positions. Reverse traversal preserves sorted output for negative steps.
The independent reference enumerates the dense source index only in small
tests. The helper validates the input roster in linear time and uses space
proportional to the returned stored pairs, not the dense length. The pandas
wrapper also copies the stored index roster. It does not
mutate the array, and does not replace pandas at runtime.

Actual pandas 2.2.3 and 3.1.2, NumPy 2.3.5: 3,456 cases per version,
crossing both integer and block indices, negative/positive bounds and
strides, empty arrays, and two integer fill values. All 6,912 native and
projected outputs match the independent value and stored-roster reference.
The older constructor uses the existing sparse index; the newer one uses
`from_indices`. No claim is made about unsupported extension dtypes.

A local diagnostic with 2,000,000 logical elements, 500 stored values and
`[3900:4300:2]` returns 200 logical elements with one stored value.
Traced peak allocation on both versions was 8,009,092 bytes native versus
21,261 and 21,223 bytes for the explicit Python projection plus pandas reconstruction
(about 376x less traced allocation in this fixture). Timings vary by machine
and these are not total-process RSS or a general speedup guarantee.

```sh
python -S -B -m unittest test_sparse_slice_receipt
python -B sparse_slice_replay.py
python -B sparse_slice_replay.py --measure
```

The first command is dependency-free; the latter two require the pinned
pandas/NumPy versions. The pure helper also tests a near-int32-limit logical
length without materializing a dense index. The issue author expressed
interest in implementing the upstream fix; this work remains independent
evidence and no duplicate upstream patch is submitted.

## Review captured sparse output without pandas

The fixed plan contains ten named cases: positive and negative stride,
clipped and empty ranges for both integer and block index kinds. The two
actual pandas versions wrote byte-identical captures. Each input has an
explicit fill value and signed int64 values beyond the binary64 exact range.
Dropping an explicitly stored fill leaves the dense value unchanged but
fails the stored-identity contract.

```sh
python -S -B sparse_slice_review.py examples/sparse-slice-plan.json examples/sparse-slice-captured.json --require-plan-sha256 550b77690f661153929d078506ca796114a033462dc986b48be136ec55078d77
```

Exit 0 means all named cases match, 1 means a valid but differing output,
and 2 means invalid or unapproved input. The report checks exact length,
positions, values, fill, index kind, and dtype against the independent
plan. The caller must approve the plan digest out-of-band. The schema is
limited to sorted, unique, signed-int64 sparse rosters, with at most 128
cases and 10,000 stored elements per case, and does not prove the origin
of the capture or support arbitrary pandas dtypes.

For the synthetic native replay only (maximum 100,000 logical elements
per case), run `python -B capture_sparse_slice_review.py examples/sparse-slice-plan.json > candidate.json`.
