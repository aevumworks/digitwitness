# Explicit ordered-basis cross products

A cross product is orientation-dependent: sorting named vector
components can flip the sign. The practical risk is silently reversing
the direction of a geometric or scientific vector. Motivation:
[xarray #12170](https://github.com/pydata/xarray/issues/12170).

Actual xarray 2026.9.0 and 2026.12.0 experiments (both with pandas 3.1.2 and NumPy 2.3.5) cover all six orders of
three labels, full-vector controls, and each missing component in one
operand. Under the **explicit** interpretation that an omitted component
is zero, 18 of 42 native calls per version give the wrong direction,
54 wrong component values. Explicitly reindex both operands in the
approved basis before crossing; all 42 controls per version pass.
The independent oracle uses integer determinant arithmetic, not xarray.

Optional native adapter:

```python
from ordered_cross_receipt import cross_on_basis
result = cross_on_basis(left, right, "component", ["lon","lat","z"], missing="zero")
```

Only one-dimensional, distinct labeled integer vectors within the stated
bounds are accepted here. The caller chooses the ordered basis and
zero-fill semantics; the adapter does not infer physical coordinate
orientation, normalize units, or assume unknown measurements are zero.

An independently approved JSON plan can be checked without xarray:

```json
{"basis":["lon","lat","z"],"left":{"lon":1,"lat":2},"right":{"lon":4,"lat":5,"z":6},"missing":"zero"}
```

```sh
python -S -B ordered_cross_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_ordered_cross_receipt
```

Observed JSON is a component-to-integer mapping. Exit 0 exact, 1 different,
2 unavailable. No inputs are modified. Both native captures include
exact observed components, and the local suite checks 300 orthogonality
and orientation identities.

## Try the actual native counterexample without installing xarray

From the repository root (Python 3.10+ only):

```sh
python -S -B ordered_cross_receipt.py examples/ordered-cross-demo/plan.json examples/ordered-cross-demo/native.json --plan-sha256 29fc44ae22e8827365e9285659ac9812cbbc66935eee088608284c1f6312149c
python -S -B ordered_cross_receipt.py examples/ordered-cross-demo/plan.json examples/ordered-cross-demo/verified.json --plan-sha256 29fc44ae22e8827365e9285659ac9812cbbc66935eee088608284c1f6312149c
```

These pinned files are from actual xarray 2026.12.0 calls: the first
returns 1 and reports three incorrect components, the verified output
returns 0. The source-basis adapter separately tests reordered inputs,
both operands missing different components, and rejects ambiguous labels
or missing-value policies other than explicit zero. The original
arrays remain unchanged. Both native builds use the supported pandas
3.1.2 dependency (xarray 2026.12.0 requires pandas >=2.3).

## Batch records without silent label alignment loss

For a labelled two-dimensional table of records and vector components,
use the same explicit basis and policy in one native operation:

```python
from ordered_cross_receipt import cross_batch_on_basis
result = cross_batch_on_basis(left, right, "record", "component",
                              ["lon", "lat", "z"], missing="zero")
```

Input record labels must be unique strings and both record rosters must
match; the right operand is explicitly reindexed to the left record
order. Component dimensions can be transposed or independently reordered.
Inputs must be bounded integer arrays so all cross products fit signed
64-bit arithmetic. The adapter compares the actual batched native
result against an independent vectorized determinant calculation.
The native suite checks 512 synthetic records per xarray build against
individual exact Python component oracles, with reversed record order,
different omitted components, and transposed input; missing or duplicate
records are rejected, and input arrays remain unchanged. This verifies
the component values, not auxiliary-coordinate metadata or physical
coordinate systems.

## Use exact record-based CSVs directly

The dependency-free file tool accepts two independently pinned source
tables and either an actual delivered CSV or a new output filename.
Every source table has a `record` column and two or three labelled
integer component columns. Component columns may be reordered; omitted
columns mean explicit zero only under the approved policy. Record IDs
are preserved literally (including leading zeros, Unicode and commas)
and aligned by identity, not row ordinal. Blank component cells,
duplicate records and different source rosters are unavailable. The
delivered output can reorder rows and columns but must contain all three
component columns.

Try four actual xarray records, deliberately reordered in the right
source and verified delivery:

```sh
python -S -B ordered_cross_csv.py examples/cross-csv-demo/plan.json examples/cross-csv-demo/left.csv examples/cross-csv-demo/right.csv --plan-sha256 c5ade657cac489d30c24d3e79c70217119daa375f8390fb653ab7b7816abea5e --received examples/cross-csv-demo/native.csv
python -S -B ordered_cross_csv.py examples/cross-csv-demo/plan.json examples/cross-csv-demo/left.csv examples/cross-csv-demo/right.csv --plan-sha256 c5ade657cac489d30c24d3e79c70217119daa375f8390fb653ab7b7816abea5e --received examples/cross-csv-demo/verified.csv
```

The first exits 1 (four wrong records, twelve wrong components, correct
record count). The second exits 0. To create an exact new result, replace
`--received ...` with `--out new.csv`. Its actual staged bytes are
independently checked and published without overwriting existing files.
A separate source plan pins both input byte SHA-256 values and the basis.
The tool requires an ordinary local filesystem supporting hard links
for new-file publication; read-only mode has no such requirement.

### Pressure replay: 50,000 records

The pinned synthetic pressure run uses reversed right-hand record labels,
50,000 rows and 150,000 exact cross components. A real staged CSV delivery
of 2,076,472 bytes is read back and independently compared to the actual
native xarray batch. Every component matches; the verified output SHA-256
is `6dbacf8848548f116d2ab98191fbc440f1705fd31282a0c95ed0fcb2af0c7841`.

Run `python -B ordered_cross_csv_pressure.py --timings` with the pinned
native runtime. One local Linux run measured 0.204 s for the in-memory
native batch and 1.549 s for source CSV parse, independent exact
arithmetic, export and actual file readback. These operations do different
amounts of work; this is not a speed ratio or hardware guarantee.
