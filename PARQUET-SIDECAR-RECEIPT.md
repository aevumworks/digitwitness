# Verify a metadata-only Parquet dataset sidecar

[Apache Arrow #56474](https://github.com/apache/arrow/issues/56474)
describes schema reconstruction in `write_metadata`: a Parquet
schema is converted to Arrow and back before appending row groups.
Even homogeneous input files may not be accepted or preserve their
original metadata.

We generated two homogeneous, six-row total datasets for each of
16 combinations of timestamp INT96, nested-list element naming,
decimal integer storage and Parquet format version. Actual PyArrow
25.0.1 and 27.0.0 gave identical outcomes, 48 calls per version:

| Sidecar creation route | Match | Different | RuntimeError |
|---|---:|---:|---:|
| Arrow schema, default writer options | 0 | 2 | 14 |
| Arrow schema, original writer options | 2 | 14 | 0 |
| Original first-file metadata plus appended row groups | 16 | 0 | 0 |

For the selected contract, the two default outputs and fourteen
same-options outputs differed from the first input's key-value
metadata, despite success. We verify the original Parquet schema,
physical and logical descriptors as exposed by PyArrow, format
version, first-file key-value metadata, same ordered row groups and
their relative file labels. This is not a general guarantee for
heterogeneous datasets, every Parquet reader, or unexposed footer
fields. The receipt does not read row values or certify data
content equivalence; approved source file hashes bind the inputs.

## Check a delivered `_metadata` file

Create an independently approved JSON plan with the ordered
list of source basenames and SHA-256 hashes of their complete bytes:

```json
{"files":[{"name":"a.parquet","sha256":"SOURCE_A_SHA256"},{"name":"b.parquet","sha256":"SOURCE_B_SHA256"}]}
```

Substitute the actual hashes. Labels must be flat ASCII Parquet
basenames; the data directory and sidecar are explicitly supplied.

```sh
python -m pip install pyarrow==27.0.0
python parquet_sidecar_receipt.py approved.json data_directory _metadata --require-approved-sha256 APPROVED_SHA256
```

The tool opens only those approved files, holds bounded source bytes,
and compares each original row group against its corresponding
sidecar entry using PyArrow's native metadata equality. It modifies
only metadata objects in memory, not any files. Output includes counts,
changed-group ordinals and matching indicators, not row values, statistics,
key-value metadata or file names. Exit 0 matches, 1 differs, 2 unavailable.
Metadata-only framing is also checked. This narrow checker refuses
nested source sidecars, incompatible schemas, duplicate labels, wrong pins
and out-of-budget inputs.

Actual tests detect reversed order, wrong paths, changed row-group
statistics with unchanged counts, changed first-file metadata and
wrong source hashes. Run the synthetic study and CLI tests:

```sh
python -B -m unittest examples.test_parquet_sidecar_native
python -B -m examples.parquet_sidecar_replay
```
