# Exact list lengths are part of a numeric delivery

[Polars #31939](https://github.com/pola-rs/polars/issues/31939) reports
that exact equality assertions can accept distinct Float64 list lengths.
A repeated sample is not the same measurement roster, even when every
shared value is identical.

The pure-standard-library receipt checks outer row count, null vs list
row, each list cardinality, and every shared ordered cell's exact
binary64 bits (including signed zero). Null cells remain explicit;
integer tokens, booleans, nonfinite values and other shapes are rejected.
The approved JSON source is pinned independently. It is intentionally
an ordered single-column checker, not a comprehensive Polars equality API.

```sh
python -S -B ragged_float_receipt.py approved.json delivered.json --approved-sha256 APPROVED_SHA256
python -B ragged_float_parquet.py approved.json delivered.parquet --approved-sha256 APPROVED_SHA256
```

The optional independent PyArrow receiver reads an ordinary local one-column
Parquet with `values: list<Float64>` (ordinary or large list). It checks
semantic row/list identity, not compression or other schema metadata.
Exit 0 exact agreement, 1 discrepancy, 2 unavailable. Inputs remain unchanged.

## Native evidence

Polars 1.44.2 and 2.2.0 each ran 180 actual `assert_series_equal` and
`assert_frame_equal` combinations on invented finite lists. Both releases
falsely accepted 36 comparisons; no exact equal control was rejected.
The independent ordered length and cell receipt distinguishes all tested
contracts. The independent Parquet adapter checks six actual files per
release plus six wrong-pin controls; source and output bytes stay unchanged.
No upstream patch or assertion contract recommendation is implied.

```sh
python -S -B -m unittest test_ragged_float_receipt
python -m pip install polars==2.2.0 pyarrow==25.0.1
python -B ragged_float_native.py
python -B ragged_float_file_replay.py
```

[1.44.2 capture](ragged-float-1442-observed.json) · [2.2.0 capture](ragged-float-220-observed.json).

## A 15 kB extract-and-run demo

[Download the fixed-source kit](examples/ragged-float-demo-kit.zip) and
extract it to a new directory. No installation is required to replay the
pinned independent JSON capture. It verifies the distributed JSON and
Parquet bytes but does not decode Parquet in this mode.

```sh
python -S -B try_ragged_float.py
```

Expect one matched and five mismatched deliveries (exit 1): repeated
sample, changed sample, null row, empty row and missing row. With PyArrow
installed, `python -B try_ragged_float.py --parquet` reads the same actual
files and produces identical findings. Both Polars releases also read the
distributed exact/repeated-sample pair and accepted it as equal; the
receipt caught the extra element. Rebuilding the ZIP reproduces its
exact bytes (SHA-256
`1a7a14c3922934cebb8238c92e7eacb02390a46af25101b80f61189917d3e291`).
