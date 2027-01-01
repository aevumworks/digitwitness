# Exact literal top-level Parquet column projection

[Arrow issue #52997](https://github.com/apache/arrow/issues/52997)
describes ambiguity when a literal top-level field `a.b` shares its
flattened name with nested field `a → b`. This can deliver extra
columns or alter the order of otherwise valid projected fields.

The independent source table contains invented nullable integers and
nested structs, with distinguishable values. Six layouts cover ordinary
names, literal-only/nested-only paths, collision order, depth, and
noncolliding prefix literals. Thirty exact top-level requests are
checked through six actual PyArrow 25.0.1 paths (180 calls).

| Path | Exact match | Mismatch |
| --- | ---: | ---: |
| ParquetFile.read | 22 | 8 |
| ParquetFile.read_row_group | 22 | 8 |
| ParquetFile.iter_batches | 22 | 8 |
| read_table (single-file fixture) | 30 | 0 |
| Read all, then select by ordinal | 30 | 0 |
| Iterate all, then select by ordinal | 30 | 0 |

No exceptions occurred in these 180 calls. Six of the eight mismatches
per affected path include an extra top-level field; the other two
return a different field order. All expected values and schema names
are derived from the original Arrow table before writing Parquet.
[Captured summary](parquet-literal-2501-observed.json) records every
mismatched field roster plus the digest of the full replay.

## Use an explicit literal selector

```python
import pyarrow.parquet as pq
from parquet_literal_projection import iter_literal_batches

with pq.ParquetFile("input.parquet") as source:
    for batch in iter_literal_batches(source, ["a.b", "z"], batch_size=1024):
        consume(batch)
```

The helper decodes every column of the chosen row groups and selects
verified ordinals from each batch. It refuses duplicate exact source
or requested names, unknown top-level fields, invalid or repeated row
groups and mismatched decoded schemas. It never writes the file. It
does not interpret dot strings as nested selectors, and does not
promise column-pushdown savings. Batch size limits output row count,
not memory bytes. The caller owns the file and any I/O. No remote
or untrusted file is needed for this experiment.

The native test verifies 90 request/row-group combinations against
the pre-write source, including reordered row groups. The separate
`read_table` result is promising for ordinary whole-file selection,
not a guarantee across arbitrary schemas or versions.

```sh
python -m pip install pyarrow==25.0.1
python -B parquet_literal_replay.py > replay.json
python -B -m unittest test_parquet_literal_projection parquet_literal_native_checks
```

Compare the replay SHA-256 against the captured summary on the same
version. This is independent product research, not a submitted
Apache Arrow patch.
