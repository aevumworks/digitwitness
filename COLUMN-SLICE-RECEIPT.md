# Check the columns delivered by an inclusive named slice

[Polars #31941](https://github.com/pola-rs/polars/issues/31941)
describes reverse named slices dropping endpoint columns.
We tested seven distinct synthetic names (including Chinese and
supplementary-plane Unicode) across every combination of
start/stop label or absent endpoint and six signed step values.
Both Polars 1.44.2 and 2.2.0 executed 384 native slices:
96 differed from the inclusive named-endpoint contract per
version, all on negative steps. The explicit ordered name-list
selection preserved every requested name and column value in all
384 cases, including nulls. Empty selections have no row-preservation
claim. Both versions produced identical canonical case hashes.

For a source CSV and a separately produced CSV, verify the
declared column selection and order without Polars:

```sh
python -S -B column_slice_receipt.py source.csv delivered.csv --start c --stop a --step -1
```

The source header is the approved roster. The reader checks
only exact ordered unique column names, not row counts, values,
types, full schemas or producer provenance. It accepts UTF-8
CSV files up to 4 MiB with nonempty, unique headers. An omitted
start or stop selects the appropriate edge in the traversal
direction. Integer endpoints and mixed label/index semantics
are deliberately outside scope. Exit 0 is exact equality,
1 is a missing, unexpected or reordered column, and 2 means
unavailable evidence. Files are read-only.

Use `expected_columns(df.columns, start, stop, step)` to obtain
an explicit list for a Polars `select` call if this label-slice
contract is what you intend. It does not patch Polars.

```sh
python -B column_slice_native.py
python -S -B -m unittest test_column_slice_receipt
```

[Actual native summary, selected cases and full canonical case digest](column-slice-observed.json).
The test independently compares every planned selection against
reversing the roster and positive slicing when step is negative.
