# Exact Arrow chunk roster, including zero-row chunks

DataFrame interchange consumers may request a fixed number of chunks.
A table can return all source rows in order and still deliver too few
chunks, or fail when the extra chunk has a schema mismatch.
Motivation: [Apache Arrow #56545](https://github.com/apache/arrow/issues/56545).

With actual PyArrow 25.0.1 and 27.0.0, each run used 240 native requests:
five positive source sizes, one/two/three typed fields (with nulls and
schema metadata), eight requested chunk counts, and a one-chunk Table or
RecordBatch. All test requests satisfy the single-source-chunk multiple
constraint. Of the Table calls in each version:

- 53 of 120 returned the exact requested count, typed fields and row values.
- 51 of 120 returned the wrong chunk count **despite identical ordered rows
  and schema**.
- 16 of 120 raised an ordinary schema/count-related ValueError.
- All 120 RecordBatch requests matched.

The native experiment inspects the underlying Arrow object of the local
interchange wrapper to verify typed values and schema; this is not a
promise that the public interchange protocol exposes metadata. The
independent explicit slicing control passes all 480 cases. It does not
patch PyArrow or change what `__dataframe__().get_chunks` returns.

Use an explicitly approved contiguous partition policy:

```python
from arrow_exact_chunks import partition, review
parts = partition(table, 6)
assert review(table, parts, 6)["matched"]
```

The adapter returns ordinary Arrow Table or RecordBatch slices, not
dataframe-protocol wrappers. For an input of four rows, six chunks
have lengths [1,1,1,1,0,0]. The partition preserves the original schema
and metadata, creates zero-row slices of the same schema, and avoids
inventing or reordering rows. The separate reader checks exact requested
count, ordered Arrow column values (Arrow equality semantics), schema
and total row count. This test is bounded to ordinary local tables;
we do not claim behavior for every Arrow extension type, NaN payload
identity, nested metadata round-trip, or large-scale performance.
The verifier may combine chunks while reviewing, unlike slicing.

```sh
python -B -m unittest test_arrow_exact_chunks arrow_exact_chunks_native_checks
python -B arrow_exact_chunks_native.py
```

The native reports list every partition-size observation, error class,
schema/value verdict, and explicit control sizes. No user data, external
model, API or service. The optional tests require PyArrow; all native
controls were actually executed on both pinned versions.

## Actual local IPC delivery

For a local Arrow IPC **file** (not a stream), independently pin its SHA256. Install the tested PyArrow version, then run:

```sh
python arrow_exact_chunks_ipc.py produce source.arrow APPROVED_SHA256 new-directory 5
python arrow_exact_chunks_ipc.py accept source.arrow APPROVED_SHA256 new-directory 5
```

The producer exclusively creates a new directory; the receiver rereads the original
and each expected part. It checks exact file roster, balanced contiguous row ranges,
Arrow schema and metadata, and Arrow logical equality (not physical-buffer identity).
Missing or duplicated empty partitions fail even if the total row count is unchanged.
An incomplete write may leave a partial directory; it must not be accepted or reused
until independently checked. The source is never rewritten. This is an offline
single-writer workflow, not an atomic multi-process publication protocol.
It reads the full approved file in memory; use sized inputs. Arrow equality semantics
apply (including its treatment of NaN); no floating-point tolerance or physical
buffer identity is claimed.
