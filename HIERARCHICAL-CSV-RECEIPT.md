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
python -B -m unittest test_hierarchical_xlsx_receipt hierarchical_xlsx_receipt_checks
python -B hierarchical_xlsx_native.py
```

Native captures are fixed under both pandas releases; actual file controls
verify a correct workbook, lost content, formulas, numeric conversion and
bad source pin. No private or externally supplied workbook is used.

## Produce a verified hierarchical workbook

Two real included XLSX files start from the same synthetic source. The native
C-engine parse and export lost two later nonempty cells; the separately
written workbook retains all literal values. Try the reader on
`examples/hierarchical-xlsx/native-c.xlsx` or `verified.xlsx` with the source
`examples/hierarchical-xlsx/approved.csv` and the digest below.

The companion writer projects the approved source using the standard-library
CSV parser and writes literal cells explicitly as Excel strings (even
formula-looking text, leading zeros and `NA`), using no pandas inference or
merged header cells. Missing cells remain blank under the declared contract.
It independently reads the actual encoded XLSX and only publishes if all row,
column and cell identities agree. The destination must be new and on a
filesystem supporting hard links; input and existing output files are never
overwritten. Unsupported XML characters or Excel cell length are unavailable,
not silently rewritten. No styles, arbitrary workbook layout or formulas
are preserved.

```sh
python -B hierarchical_xlsx_export.py examples/hierarchical-xlsx/approved.csv --header-depth 2 --source-sha256 ee6c043c5ec312e931a9f4953497c1ba20c10f4a629a4d67dec2ebf56d8a7f7d --out delivered.xlsx
python -B hierarchical_xlsx_receipt.py examples/hierarchical-xlsx/approved.csv delivered.xlsx --header-depth 2 --source-sha256 ee6c043c5ec312e931a9f4953497c1ba20c10f4a629a4d67dec2ebf56d8a7f7d
```

72 seeded actual workbook roundtrips span one to four header levels, repeated
upper labels, leading zero strings, multilingual content, CR/LF, quoted
commas, and formula-looking literal strings. Actual new-file CLI controls
independently read the formula-looking value as a string cell and verify
no overwrite or bad source pin publication. This is a bounded literal-data
workflow, not a general spreadsheet transformation engine.

The dependency-free discovery suite checks the captured summary; real workbook
reader and writer controls run in the dedicated openpyxl CI jobs (or locally
with `python -B -m unittest hierarchical_xlsx_receipt_checks hierarchical_xlsx_export_checks`).

### Literal carriage returns across writer backends

Cross-platform checks exposed two independent line-ending boundaries:
the openpyxl standard-library XML writer can emit a raw carriage return,
which XML parsing normalizes to LF; on Windows its text-file writer can
also translate an original LF into CRLF. The lxml-backed writer encodes
literal CR as a character reference. The exporter reconstructs only the
freshly generated inline cells containing CR or LF from their approved
source strings, rejecting unexpected generated representations or missing
cells. All other ZIP members are unchanged, existing workbooks are never
patched, and the actual workbook is independently read back before delivery.
A literal `&#13;` string is still literal text.

The same 72 roundtrips and explicit CR/CRLF, XML-looking text and archive
member controls run under both writer backends. A separate regression
simulates Windows text-stream newline translation before readback. No lxml
package is necessary for the standard-library writer route.
