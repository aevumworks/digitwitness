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
