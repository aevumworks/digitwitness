# HDF5 selection order and write identity receipt

A selection order is part of the data-delivery contract. Sorting physical indices without permuting values can store the right values at the wrong locations, even when counts and sums match.

Approve a bounded one-dimensional original integer vector, distinct nonnegative in-range indices in logical order, and replacement values in that same order:

```json
{"source":[10,20,30,40],"indices":[3,1],"replacement":[-1,-2]}
```

The expected selected read is `[40,20]`; the expected complete post-write vector is `[10,-2,30,-1]`. Record the actual read and actual complete vector independently (not a reconstruction from the plan) as `{"read":[40,20],"after":[10,-2,30,-1]}`.

```sh
python -S -B hdf5_index_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_hdf5_index_receipt
```

The pure schedule helper returns the sorted physical indices, corresponding sorted replacement values, and inverse read permutation. It does not open or edit files. The verifier checks every position, including unselected guards, and identifies wrong write positions. Exit 0 exact match, 1 discrepancy, 2 invalid input. This is not a transactional write mechanism or a general multidimensional HDF5 selection implementation.

## Actual bounded local HDF5 replay

h5py 3.15.1 and 3.16.0 with NumPy 2.3.5 each exercised all 200 ordered distinct selections of length 2–4 from five in-bounds indices against four unsigned integer dtypes and one signed dtype: 1,000 actual read/write scenarios per version. In each:

- On unsigned dtypes, 700 reads silently returned the wrong order and 700 writes silently placed replacement values at the wrong selected positions.
- Signed arrays rejected all 175 unsorted selections for both read and write, without changing the dataset on rejected writes.
- The explicit sorted-index schedule plus value permutation and inverse read permutation matched all 1,000 independent full-vector receipts, with unselected guards unchanged.

These are synthetic tiny local datasets only. The experiment was motivated by [h5py #3079](https://github.com/h5py/h5py/issues/3079). It verifies caller-side ordering semantics, not an upstream library change or permission to modify existing datasets.

```sh
python -m pip install h5py==3.16.0 numpy==2.3.5
python -B hdf5_index_replay.py
```


## Inspect actual HDF5 file artifacts (optional h5py)

For trusted local HDF5 files, the independent receipt can now directly inspect the actual stored vectors rather than requiring a hand-converted JSON observation. Use the original approved plan, an approved HDF5 file containing a root dataset named `source`, and the actual output artifact containing root datasets `read` (the provider's captured selection result) and `after` (the full resulting vector). The original approved file must agree exactly with the plan's source vector. The verifier pins both the plan and approved original file, and reports the observed artifact's SHA-256. It opens the files read-only from bounded in-memory snapshots; it never performs the user's write.

```sh
python -B hdf5_file_review.py plan.json original.h5 result.h5 --plan-sha256 APPROVED_PLAN_SHA256 --approved-sha256 APPROVED_HDF5_SHA256
```

Supported scope: ordinary unfiltered root hard-linked, one-dimensional signed 64-bit integer datasets in trusted local files no larger than 32 MiB; no virtual or external storage. This is not a sandbox, format validator for arbitrary hostile input, or general HDF5 access tool. Missing or unsupported evidence and stale pins exit 2; mismatched observed contents exit 1; exact agreement exit 0.

Actual CLI verification on h5py 3.15.1 and 3.16.0 created small HDF5 artifacts in temporary Unicode/space-containing paths. Per version six verdicts were exercised: corrected mapping passes, actual native unsigned write/read ordering fails, a changed unselected element fails, incorrect read with correct write fails, missing read dataset is unavailable, stale approved pin is unavailable. Every input's bytes remained unchanged by the verifier. No claim of real-world transactional writes or authorization to modify customer files.

```sh
python -S -B -m unittest test_hdf5_file_review
python -B hdf5_file_review_native.py
```
