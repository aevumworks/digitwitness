# A requested array copy can still share the mutable source buffer

[Apache Arrow #56431](https://github.com/apache/arrow/issues/56431)
reports that a NumPy copy of an Arrow timestamp/duration Array can remain
a read-only view of the NumPy buffer. A later mutation changes the
supposed snapshot. The related single-chunk behavior is discussed in
[#49384](https://github.com/apache/arrow/issues/49384).
We reproduced both boundaries on released PyArrow 22.0.0, 25.0.1,
and 27.0.0 using NumPy 2.3.5.

The narrow adapter requests an explicit NumPy-owned copy of the Arrow
conversion result and checks the actual returned ownership/writability:

```python
from arrow_snapshot_ownership import owned_snapshot

# array is an Arrow Array/ChunkedArray in the supported profile.
snapshot = owned_snapshot(array)
```

Supported: timezone-naive timestamp and duration and non-null signed
int64/float64, length 1..1,000,000, no object dtype, no general type
conversion promise. Temporal nulls retain the native NumPy representation
(NaT in this profile). This is a point-in-time copy from a **quiescent**
source, not a synchronization mechanism for concurrent buffer writers.
It does not guarantee ownership of indirect data for arbitrary dtypes,
modify user arrays, or force ownership on unrelated calls.

## Actual mutation evidence

The trial uses solely locally allocated synthetic buffers. Four timestamp
units, four duration units, int64 and float64 controls, across full array,
offset slice, single chunk, two chunks, and temporal-null cases: 48
cases per version. For each case, both the native `np.array(arrow,
copy=True)` and the explicit owned-snapshot adapter run on separate
identical inputs. The test checks the exact dtype/shape/initial bytes,
memory sharing, writability, mutation visibility from the original source,
and whether writing the result changes source bytes.

| Actual Arrow version | Native calls | Independent correct native copies | Shared/read-only native views | Owned adapter passes |
| --- | ---: | ---: | ---: | ---: |
| 22.0.0 | 48 | 22 | 26 | 48/48 |
| 25.0.1 | 48 | 22 | 26 | 48/48 |
| 27.0.0 | 48 | 22 | 26 | 48/48 |

Every native result initially has the exact expected bytes. Yet **all
26 shared/read-only results change when the test mutates the original
buffer**. These represent full/sliced/single-chunk temporal inputs and
the single-chunk int64/float64 controls. The two-chunk and masked
temporal cases match in this study. Across the three versions, 78 of
144 native copies share the underlying mutable source; all 144 explicit
snapshots pass, including a write to the result that leaves source bytes
unchanged. No real user or external data is involved. Do not mutate
production Arrow buffers to test ownership.

```sh
python -m pip install pyarrow==27.0.0 numpy==2.3.5
python -B examples/arrow-snapshot-ownership-replay.py
python -S -B -m unittest test_arrow_snapshot_ownership
```

Reports: [22.0.0](examples/arrow-snapshot-22.0.0.json),
[25.0.1](examples/arrow-snapshot-25.0.1.json),
[27.0.0](examples/arrow-snapshot-27.0.0.json). These are exact
observations on chosen data, not a blanket Arrow immutability or
copy-semantics guarantee. No upstream patch or duplicate issue is sent.
