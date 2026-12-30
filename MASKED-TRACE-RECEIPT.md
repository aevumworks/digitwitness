# A masked trace can silently change value and type

[NumPy issue #33432](https://github.com/numpy/numpy/issues/33432) describes
masked-array trace losing the imaginary component or promoting the default
result to float64. We independently exercised NumPy 2.3.5 and 2.5.5 on
648 synthetic cases each: nine dtypes, three array/axis arrangements,
three offsets, four masks and with/without an output buffer.

The explicit contract here is the mathematical trace of the array
with masked values treated as zero, and the dtype/output-buffer behavior
of the equivalent native ndarray trace. Python scalar sums independently
check the zero-filled numerical control for all fixtures. These are
controlled finite integer-valued inputs, not arbitrary floating precision
or a new definition of masked-array semantics.

Both installed versions gave the same result counts:

| Check | Native masked trace, per version |
| --- | ---: |
| Mathematical value matches | 452/648 |
| Output dtype matches | 288/648 |
| Returned requested out object | 243/324 |
| Requested out value matches | 258/324 |
| All applicable conditions match | 213/648 |

Large int64 and uint64 inputs above 2^53 lose exact value in 44 of 72
cases per dtype. Complex64 and complex128 values match only 18 of 72
cases per dtype; all-masked zeros are mathematical matches even when
the dtype differs. The exact zero-filled ndarray control matches all
648 cases per version. No live or upstream change is involved.

## Verify a selected exact 2-D trace independently

Use a separately approved finite rectangular matrix and boolean mask.
The dependency-free receipt supports int64, uint64, complex64 and
complex128 only, with integer-valued components and a conservative
absolute-sum bound to exclude overflow and rounding. Complex numbers are
specified as integer pairs [real, imaginary]. The observed scalar may
be real or complex; the receipt separately reports numerical equality
and declared dtype equality.

```json
{"dtype":"complex128","matrix":[[[1,2],[3,0]],[[4,0],[5,-1]]],"mask":[[false,false],[false,false]],"offset":0}
```

Expected observed scalar:

```json
{"dtype":"complex128","value":[6,1]}
```

```sh
python -S -B masked_trace_receipt.py approved.json observed.json --require-plan-sha256 SHA256
python -S -B -m unittest test_masked_trace_receipt
```

Exit 0 matches, 1 mismatches, 2 invalid/unavailable. The receipt does not
verify actual buffer identity (that is a separate native experiment),
general floating-point reductions, arbitrary dimensions, model outputs,
or nonzero fill semantics. It reads no NumPy arrays, only selected
independently captured scalar evidence. In the 96 directly supported
2-D native cases per version the receipt accepted 16 and rejected 80,
and accepted all 96 independent zero-filled controls. Other 3-D/dtype
cases in the native study are not covered by the receipt.

```sh
python -m pip install numpy==2.5.5
python -B masked_trace_replay.py
```
