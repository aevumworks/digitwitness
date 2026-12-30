# Nested integer round-trip receipt

Arrow list columns commonly contain nullable elements, including integer
IDs that are larger than binary64's exact-integer range. A successful
pandas conversion and even a restored Arrow type declaration are not
evidence that the original IDs survived.

## Native experiment

PyArrow 25.0.1, pandas 2.2.3 and NumPy 2.3.5: 48 actual round trips across signed and
unsigned 64-bit integer leaves, three list containers (ordinary, large,
fixed-size), with and without child nulls. All fixtures include a null
list and boundary integers; variable-width lists include an empty list.
The four conversion combinations use default or Arrow-backed pandas
dtypes, and inferred or explicit original Arrow schema on return.

| pandas conversion | Return schema | exact declaration and rows | exact numeric rows | null topology |
| --- | --- | ---: | ---: | ---: |
| default | inferred | 2/12 | 4/12 | 12/12 |
| default | explicitly restored | 4/12 | 4/12 | 12/12 |
| Arrow-backed | inferred | 12/12 | 12/12 | 12/12 |
| Arrow-backed | explicitly restored | 12/12 | 12/12 | 12/12 |

Eight explicit restoration cases have the original list type, child
type and null topology but different integers. For example a nullable
list containing 9007199254740993 can round to 9007199254740992 before the
original int64 schema is restored. This is an observed conversion
property, not a claim that all pandas/Arrow conversions or IDs fail.
The Arrow-backed conversion preserves all tested examples:

```python
frame = source.to_pandas(types_mapper=pd.ArrowDtype)
restored = pa.Table.from_pandas(frame, schema=source.schema, preserve_index=False)
```

Check the actual values against the independently retained source. The
example does not guarantee other nested schemas, operations or versions.

```sh
python -m pip install pyarrow==25.0.1 pandas==2.2.3 numpy==2.3.5
python -B arrow_nested_integer_replay.py
python -S -B -m unittest test_nested_integer_receipt
```

For a trusted in-memory single Arrow list array, capture original and
observed arrays separately using `arrow_nested_integer_replay.capture`.
The return is JSON bytes with decimal integer strings, canonical
hexadecimal binary64 values (when observed), and separate null list,
empty list and null element representations. Save local bytes only
if appropriate. Pin the approved capture before reviewing the other:

```sh
python -S -B nested_integer_receipt.py source.json received.json --require-approved-sha256 SHA256
```

The report separately checks supported list declaration, ordered
numeric rows and null topology using exact rationals. It emits counts
and hashes rather than row values. Scope: one list level, int64/uint64
approved leaves, int64/uint64/finite float64 observation, bounded small
captures, exact row ordering. It ignores field names, metadata,
offset layout, and child bytes hidden by a null parent. It is not a
general Arrow schema validator or file importer. No mutation or
external service.

[Observed results](arrow-nested-integer-observed.json)

## Direct Arrow IPC file capture

For a trusted local Arrow IPC **file** (not a streaming IPC source),
select a unique column and capture rows in record-batch order:

```sh
python -B arrow_nested_integer_replay.py --capture-ipc source.arrow --column items > source.json
python -B arrow_nested_integer_replay.py --capture-ipc received.arrow --column items > received.json
python -S -B nested_integer_receipt.py source.json received.json --require-approved-sha256 APPROVED_SHA256
```

Use fresh output filenames and independently pin the original capture.
The output contains the selected column's values; keep it local and
only share the count-only review when appropriate. Captures are read-only.
The profile limits the input file to 16 MiB, 1,000 record batches and
100,000 rows/leaf positions combined, with a 2 MiB JSON capture limit.
This is intended for small trusted files, not a general memory bound or
a parser for arbitrary streaming inputs.

`python -B arrow_nested_ipc_trial.py` writes only fictional temporary IPC
files, with different batch boundaries. The independent actual file
capture matches the original array projection. Rebatching and Arrow-backed
roundtrip pass; an explicitly restored but rounded list and a reorder
fail; missing/duplicate column names return 2. Three declared empty IPC
files retain type and empty roster. All input file hashes remain unchanged.
[Recorded native output](arrow-nested-ipc-observed.json).
