# Preserve cells after a short row in a multi-header CSV

A CSV can have the right hierarchical column names and row IDs but lose
nonempty cells in later rows. Motivation: [pandas #73364](https://github.com/pandas-dev/pandas/issues/73364).

The local native study varies two/three header levels, two/three/five data
columns, one/two absent trailing cells when possible, short-row positions 0,
1 and 3, and numeric-looking or quoted literal text. Each route uses explicit
`dtype='string'`, `keep_default_na=False`, `na_values=['']`, and `index_col=0`.
A separate standard-library CSV projection specifies the literal result.

| Native route | pandas 2.2.3 | pandas 3.1.2 |
| --- | ---: | ---: |
| C engine | 40/60 exact; 20 wrong | 40/60 exact; 20 wrong |
| Python engine | 60/60 exact | 60/60 exact |
| Explicit trailing-cell padding, C engine | 60/60 exact | 60/60 exact |

All 40 incorrect results returned normally, without warnings, discarding 168
nonempty later cells across both versions. The 360 native calls are bounded
synthetic cases, including literal leading-zero fields, `NA`, commas and
quoted multiline data. Padding is an independently verified adapter for this
explicit contract, not a general pandas fix or arbitrary missing-value policy.

## Check the received table or prepare a rectangular copy

The source is ordinary UTF-8 CSV (optional BOM), 1–4 header rows. The first
column is a unique literal row ID; its top header is nonempty and subsequent
header levels must be empty. Every data column has a unique nonempty tuple of
literal labels. Empty data cells and absent trailing cells explicitly mean
null; everything else is literal text (including `NA`, `001` and whitespace).
Long rows, duplicate IDs/columns and nonrectangular headers are unavailable.
The total source is bounded to 8 MiB, 100,000 rows, 128 data columns and one
million logical cells.

Capture the actual receiver output independently as JSON, e.g.

```json
{"columns":[["a","c"],["b","d"]],"rows":[{"id":"x","values":["001",null]},{"id":"y","values":["NA","003"]}]}
```

Use the independently approved source hash:

```sh
python -S -B hierarchical_csv_receipt.py source.csv --header-depth 2 --source-sha256 APPROVED_SHA256 --observed received.json
```

Exit 0 exact, 1 differs, 2 unavailable. It reports row/column order agreement,
cell discrepancy/lost nonempty counts and up to 32 zero-based cell positions
when identity aligns. No source values are printed. To produce a rectangular
copy (retaining original logical strings and nulls, not quoting/line-ending
bytes), use `--emit-padded` instead of `--observed`. The result is stdout
bytes; direct it to a new file with a binary-preserving host, never the input.
Alternatively call `padded_csv(raw_bytes, depth)` directly in Python.

```sh
python -S -B -m unittest test_hierarchical_csv_receipt
python -B hierarchical_csv_native.py
```

300 seeded independent CSV cases check logical preservation, including
BOM, embedded CR/LF, commas, quotes and non-ASCII text. Actual CLI controls
check unavailable pins, invalid output, wrong row order and lost cells.
The native replays are pinned separately and compare recorded observations.

## Check a real XLSX delivery rather than its intermediate JSON

A successful workbook export can keep all expected rows and hierarchical
headers even when the CSV parser has already lost data. We ran 96 real
CSV→XLSX writes across the same two pandas releases and openpyxl 3.1.5,
with a separate actual workbook reader. Each release has 16 source cases
for each route (C, Python, explicitly padded C). The C route returned eight
wrong workbooks and lost 24 nonempty cells per release. Both other routes
passed all 16 cases per release. The exact logical observation hashes match
between releases; workbook ZIP bytes are not used for this comparison.

```sh
python -B hierarchical_xlsx_receipt.py source.csv delivered.xlsx --header-depth 2 --source-sha256 APPROVED_SHA256
```

This optional openpyxl reader accepts one worksheet with the literal full
header tuple in each data column, first-column ID, one blank spacer row
and literal string/null data cells. It refuses formula and numeric cells
rather than trusting displayed text or cached values. It does not evaluate
formulas, reconstruct merged/implicit header labels or interpret Excel
formatting. Other XLSX layouts are unavailable. The approved CSV, delivered
workbook and source digest are independent; the tool reads both without
modification. Exit 0 matches, 1 differs, 2 unavailable.

```sh
python -B -m unittest test_hierarchical_xlsx_receipt
python -B hierarchical_xlsx_native.py
```

Native captures are fixed under both pandas releases; actual file controls
verify a correct workbook, lost content, formulas, numeric conversion and
bad source pin. No private or externally supplied workbook is used.
