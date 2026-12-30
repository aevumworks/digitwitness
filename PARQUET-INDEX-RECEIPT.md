# The same Parquet data values do not establish the same pandas row identity

PyArrow can encode a pandas RangeIndex as metadata, whereas other indexes may be physically stored columns. See [Arrow pandas integration](https://arrow.apache.org/docs/python/pandas.html#handling-pandas-indexes) and [Parquet writer options](https://arrow.apache.org/docs/25.0/python/generated/pyarrow.parquet.write_table.html). The approved delivery contract should specify whether the observed pandas receiver must restore ordered index keys, names, and the data-column roster.

In a native replay with pandas 2.2.3 and PyArrow 25.0.1, three independent synthetic index forms (nonzero stepped RangeIndex, literal text labels, and two-level MultiIndex) each use three `preserve_index` settings and two `store_schema` settings. All 18 real Parquet outputs retain the same three values in the `value` column. Only 6/18 restore the logical index/name/column roster. Physically stored index labels can become ordinary columns when schema retention is disabled; metadata-only RangeIndex can be lost altogether. A RangeIndex materialized as an ordinary integer Index passes logical equality and separately reports a representation difference. This tests one actual receiver path, not arbitrary Parquet semantics or an upstream bug.

```sh
python -B parquet_index_replay.py
python -B parquet_index_replay.py --capture received.parquet > received.json
python -S -B parquet_index_receipt.py approved.json received.json --require-approved-sha256 HEX
```

An approved original might be `{"names":["row"],"keys":[[10],[12],[14]],"columns":["value"],"index_kind":"RangeIndex"}`. Retain its digest independently. The captured receiver uses the same shape. The receipt compares ordered per-level key types and values, level names and ordered data-column roster; exact text and integer keys only. Index representation is reported separately, not used as a logical identity gate. It does not compare underlying data cell values, dtypes, index categorical domain, missing values, timezone semantics or arbitrary metadata. Bounded native capture uses trusted local Parquet only (16 MiB, 100,000 rows, 1,000 columns) and does not mutate the source. The dependency-free receipt reports ordinals rather than key values. Exit 0 means the declared check matches, 1 means mismatch, 2 means unavailable/invalid evidence. Captures themselves contain keys, so retain them privately. [Observed cases](parquet-index-observed.json).
