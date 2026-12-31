# A correct in-place return object can contain the wrong values

[NumPy #33894](https://github.com/numpy/numpy/issues/33894) reports
silent output changes when concatenate or stack reads array views that
overlap their explicit output.

For a declared in-place transformation, the independent receipt reads
**all source indices from the approved original buffer**. It then places
that logical concatenation at the approved physical write indices.
It verifies every intended output and every untouched slot separately.
The result is not inferred from the receiver's output, and this is not
a general memory-alias or dtype conversion checker.

## Measured native outcomes

We used small bounded arrays, three lengths, three split positions,
contiguous, reversed and strided output views, and int32, int64 and
exactly representable float64 integer values. These are all valid
in-buffer views, no out-of-range access. In each of NumPy 2.3.5 and 2.6.0:

| Path | Wrong / tested |
| --- | ---: |
| concatenate: prepend, rotate left, rotate right | 243 / 243 |
| concatenate: append, reverse, disjoint controls | 0 / 243 |
| stack: swap rows | 27 / 27 |
| staged source copies for concatenate and stack | 0 / 513 |
| take: independent index rotation | 0 / 3 |

There are 1,029 native calls per version and 2,058 across both. All
returned explicit output identities and untouched buffer slots remain
correct, even though 540 native outputs have wrong intended values.
Source copies in these finite controls prevent sequential reads of
already-overwritten slots; no claim about arbitrary dtype conversion,
concurrency, huge arrays or performance.

```sh
python -B concat_snapshot_replay.py
python -S -B -m unittest test_concat_snapshot_receipt -v
```

## Use the independent receipt

The plan specifies the original flat buffer, unique ordered physical
write indices, and source/literal segments in logical order:
```json
{"original":[99,1,2,3,4,88],"write_indices":[4,3,2,1],"segments":[{"source_indices":[1,2]},{"literals":[7,8]}]}
```
The intended full output is `[99,8,7,2,1,88]`. The observed file contains
the full backing buffer after the operation as exact signed integer
values. This representation deliberately checks logical values rather
than storage-byte identity. Pin the independently approved plan:
```sh
python -S -B concat_snapshot_receipt.py approved.json observed.json --plan-sha256 APPROVED_SHA256
```
Exit 0 match, 1 discrepancy, 2 invalid or unavailable evidence.
A wrong intended slot and an unintended modified guard are distinct reports.

## Practical 1-D adapter

For ordinary bounded native int32/int64/float64 vectors with a writable,
non-overlapping output view, `concat_snapshot_adapter.concatenate_snapshot(parts,out)`
copies the input segments that NumPy conservatively reports may overlap
the output before sending them to concatenate. Non-overlapping segments
can be reused without copying. Inputs must have the same dtype and the
total segment length must match the output. Bad shape/dtype is rejected
before writes. This is not a general transaction, concurrent-mutation
protection, arbitrary-stride buffer certification or dtype converter.

The optional actual NumPy replay checks 486 combinations of the earlier
1-D cases, including the complete backing buffer and return identity:
```sh
python -B concat_snapshot_adapter_replay.py
python -B -m unittest test_concat_snapshot_adapter
```

In the local NumPy 2.3.5 run all 486 results, guards and output identities
matched. The hosted version matrix also reruns the adapter tests; do not
infer performance or support for every kind of ndarray from these cases.
