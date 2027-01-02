# Sum exact nullable integer CSV tables without installing Pandas

The [numeric alignment study](NULLABLE-ADD-RECEIPT.md) and
[checked Pandas adapter](NULLABLE-ADD-EXACT.md) show why a successful
DataFrame addition is not evidence of precise integer delivery.
This small offline program accepts two original byte-pinned CSVs,
explicit row-key and dtype semantics, and an independently approved plan.
It returns sorted outer row/column alignment with one missing operand
treated as zero, both missing retained as blank, and exact 64-bit
range checks. It does not cast rounded floats or infer column types.

Download [portable application](nullable-add-csv-demo/nullable-add-csv.pyz),
[left CSV](nullable-add-csv-demo/left.csv),
[right CSV](nullable-add-csv-demo/right.csv), and
[approved plan](nullable-add-csv-demo/approved.json).
Python 3.10+ standard library only.

```sh
python -S nullable-add-csv.pyz left.csv right.csv approved.json new.csv --sha256 APPROVED_SHA
```

The actual [delivered CSV](nullable-add-csv-demo/delivered.csv) contains
15 independently checked cells, including values above 2^53, a leading-zero
row identifier, a quoted comma identifier, blank and zero, and missing
rows/columns. Actual Pandas 2.2.3 and 3.1.2 independently read both sources
and the output with explicitly declared string identifiers and nullable
Int64 values; all 15 cells matched per reader.

Input CSV is UTF-8, first column is the explicitly named unique row key,
other unique columns are canonical decimal integers or blank, each source
has at least one row. Duplicate keys/headers, noncanonical integer text,
malformed width, wrong source/plan digest, overflow, and existing output
are refused. At most 100,000 cells per input or output. A temporary file
is verified before an exclusive hardlink publishes it; filesystems without
hardlinks are not supported by this delivery step. The tool preserves
source bytes. Import the result into spreadsheets with text-formatted IDs;
CSV carries no Excel cell types and this is not spreadsheet formula sanitization.

```sh
python -S -B -m unittest test_nullable_add_csv
```

Approved demo SHA-256: `2228c817aa9b6fd11b5326275492b3e7578143cb7055138ece64b90577d5414b`.

Application SHA-256: `489d68e8c8fd93b6694c2c005871623c2a8592053aa2f3fc049cd95e014ab32f`.
