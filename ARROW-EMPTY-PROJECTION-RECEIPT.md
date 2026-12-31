# Arrow zero-column cardinality receipt

A projection that selects no columns can retain thousands of logical rows.
An empty schema does not establish that a delivery contains zero rows.
For example, an intermediate dataset might keep only the number of matched
records while discarding the columns.

## Actual observations

[Apache Arrow issue #56514](https://github.com/apache/arrow/issues/56514)
reports a row-count loss during Python pickling. We independently evaluated
synthetic tables and record batches with 0, 1, 3, 257 and 4,097 rows, on
PyArrow 25.0.1 and 27.0.0. Each version yielded:

* Python pickle protocols 4 and 5: 16 nonempty cases lost their entire
  cardinality; four zero-row controls matched.
* Native Arrow IPC file and stream, one-row and 128-row batching:
  all 40 cases preserved the expected count.
* Five real CLI controls: correct, lost rows, wrong width, malformed IPC,
  and explicitly wrong IPC form returned 0, 1, 1, 2 and 2.

Only self-generated pickle bytes were decoded inside the experiment.
No user-supplied pickle should ever be decoded with this utility.

## Apply the receipt

With PyArrow installed, provide the trusted local IPC artifact, its actual
container form, and the approved row count from an independent plan:

```sh
python -B arrow_empty_projection_receipt.py result.arrow --form file --expected-rows 4097
```

Exit 0 means zero columns and exact logical row count; 1 means a different
count or a nonempty projection; 2 means unavailable or outside the supported
scope. The receiver sums native record-batch row counts rather than inferring
them from column lengths. It does not modify the input.

Scope: trusted local Arrow IPC, at most 8 MiB input, 100,000 batches and
2^40 logical rows. This is a cardinality check, not a schema metadata,
file-integrity, authenticity, security or full dataset equality check.
The byte and batch bounds are operational limits, not a sandbox.

## Reproduce

```sh
python -S -B -m unittest test_arrow_empty_projection_receipt
python -B arrow_empty_projection_replay.py
```

Version-specific archived observations and native CI pin the actual
experiment. The receipt is independent of the producer's serialization path.
