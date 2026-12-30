# Chunking should not change the population excess kurtosis

[Apache Arrow #56411](https://github.com/apache/arrow/issues/56411)
reports a numerical problem in combining large chunk moment summaries.
The reporter provides a proposed correction; this project provides
independent verification of a delivered result, not an upstream patch.

Actual PyArrow 25.0.1 and 27.0.0, with NumPy 2.3.5, were evaluated
on evenly spaced integers from zero through N-1 encoded as exact
binary64 values. Five row counts from 2,000,000 to 4,194,304, sorted
or strided chunk layouts, and 1, 2 or 4 chunks gave 30 calls per
version. Both versions had 22 matched and 8 differing results
under an absolute tolerance of 1e-10. A separate streaming integer
reference agreed with the closed-form population excess kurtosis
for every row count.

| Rows | Layout | Chunks | Reported result (rounded) | Reference |
|---:|---|---:|---:|---:|
| 2,097,152 | sorted | 2 | -2.325 | -1.2 |
| 2,200,000 | sorted | 4 | -2.946 | -1.2 |
| 4,194,304 | sorted | 2 | infinite | -1.2 |

All single-chunk controls matched. This is a test of specific
versions and arithmetic, not a general numerical accuracy claim.

## Verify a delivered statistic independently

For an independently approved file of consecutive little-endian
signed 64-bit integers (raw bytes, no header, no nulls), the
standard-library receipt calculates exact raw integer power sums
through order four in a single streaming pass, binds the bytes
with SHA-256 and derives the population excess kurtosis as an exact
rational. Integer arithmetic avoids intermediate fixed-width overflow;
the receipt does not rely on a floating-point merging implementation.
The source must contain at least two values, have nonzero variance,
and contain at most 16 million values.

Example (substitute the approved source hash and the actual reported
binary64 hex string from your producing tool, not a reconstructed value):

```sh
python -S -B kurtosis_receipt.py approved.i64le --require-source-sha256 APPROVED_SHA256 --observed-hex=-0x1.3333333333333p+0
```

Use Python `float(value).hex()` to preserve the observed binary64
value. The default absolute tolerance is 1e-10; you can supply
`--absolute-tolerance` between 0 and 0.001. Infinity and NaN are
explicit mismatches for a nonconstant approved integer source.
Exit 0 matches, 1 differs, 2 unavailable or invalid evidence.
Neither source values nor calculated statistics are printed. The
contract is population excess kurtosis (biased, no missing values),
not adjusted sample excess or generic floating-point input.

Native replay and exact unit tests:

```sh
python -S -B -m unittest test_kurtosis_receipt
python -m pip install pyarrow==27.0.0 numpy==2.3.5
python -B -m examples.arrow_chunked_kurtosis_replay
```

All fixture values are synthetic. Four tests exercise exact central
moment agreement across small signed integer arrays, translation near
the signed-int64 limit, partial reads, pins, nonfinite and invalid
outputs, CLI status and unchanged source bytes.
