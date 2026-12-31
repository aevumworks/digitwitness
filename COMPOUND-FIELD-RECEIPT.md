# A nested record update needs more than a successful write

[H5py #3081](https://github.com/h5py/h5py/issues/3081) describes a valid nested compound field update that raises on a structured array. To distinguish a completed operation from a merely matching end state, record both producer completion and the actual full reopened records.

The independent receipt accepts an approved JSON plan with an original ordered record roster, the top-level nested field to replace, a contiguous start index, and ordered replacement records. It checks every leaf in the reopened result, identifies changed unselected rows or sibling fields separately, and never writes an HDF5 file. Only bounded consistent nested signed-integer records are supported. Shape errors are unavailable evidence; failed producer completion fails even when an intended no-op left the destination correct.

```sh
python -S -B compound_field_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_compound_field_receipt
```

Example plan:

```json
{"before":[{"id":1,"pos":{"x":10,"y":20},"tag":9}],"field":"pos","start":0,"replacement":[{"x":70,"y":80}]}
```

Example observation (capture from the actual operation and reopened data):

```json
{"producer_completed":true,"after":[{"id":1,"pos":{"x":70,"y":80},"tag":9}]}
```

Exit 0 exact and completed, 1 discrepancy or incomplete operation, 2 unavailable evidence. This is a JSON handoff check, not an HDF5 parser, transaction, or authorization to write any existing file.

## Native tiny-file calibration

Actual h5py 3.15.1 and 3.16.0, NumPy 2.3.5, each ran 36 invented local HDF5 cases: two compound layouts, three contiguous selections, no-op/changed values, three native write forms. Reopened all actual files independently. Per version:

- structured field: all 12 operations raised; six no-op snapshots still matched, six intentional changes did not;
- tuple-list field: all 12 completed and matched;
- full selected-record control: all 12 completed and matched, including sibling and unselected guards.

The controls use newly created temporary files only. This does not establish safe concurrent or transactional updates, nor a universal workaround for arbitrary dtypes.

```sh
python -m pip install h5py==3.16.0 numpy==2.3.5
python -B compound_field_native.py
```

[3.15.1 capture](compound-field-315.json), [3.16.0 capture](compound-field-316.json).
