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

## Review controlled snapshot evidence without Arrow installed

```sh
python -S -B try_arrow_snapshot_ownership.py
```

This uses actual captured word-level evidence from five synthetic
controlled cases on each of the three releases: full timestamp,
sliced duration, single-chunk int64, two-chunk timestamp and full
int64. The native and explicitly owned conversions are performed on
separate identical source buffers. All captures are byte-identical
between the versions. Three native cases fail, two native cases and
five owned cases pass per version.

The CLI approves the exact raw 64-bit source words, dtype, selected
contiguous interval, and two independently distinguishable mutations.
The captured observation includes raw source and snapshot words before
the mutations, after the source mutation, and after the attempted
snapshot write. It includes actual alias, writability and write-attempt
observations. The verifier independently derives each expected state:
the source must actually be changed, the snapshot cannot change with
it, the snapshot must be writable and its own write must be visible,
and source bytes must remain independent. It does not trust a single
"copy succeeded" flag.

```sh
python -S -B arrow_snapshot_review.py plan.json trace.json --require-plan-sha256 APPROVED_PLAN_SHA256
```

The schema is available in the [actual capture bundle](examples/arrow-snapshot-captured.json).
A plan is an independently approved **controlled synthetic experiment**,
not instruction to mutate a production Arrow buffer. Input uses
signed 64-bit words representing the exact bit patterns, not decimal
temporal interpretations; this trace profile excludes null/masked
elements. The read-only command assumes that capture identity and
provenance are established separately; it cannot prove actual memory
aliasing solely from JSON. It bounds files to 2 MiB and word arrays
to 10,000. Exit 0 matches, 1 differs, 2 unavailable.

The demo runs 18 actual CLI decisions: seven matches, seven mismatches,
four unavailable. Additional controls catch failure to perform the
source mutation, a changed snapshot despite a nonalias flag, writeback
to the source, a missing effective result write, truncated evidence,
stale/unapproved plans and duplicate keys. Recreate captures with
`python -B examples/arrow-snapshot-ownership-capture.py` on any pinned
release; no real source files are modified.

For physical temporal missingness, see the separate
[explicit validity sidecar experiment](ARROW-TEMPORAL-VALIDITY.md).
Ownership of a projected NumPy array cannot recover Arrow's independent
validity bitmap.
