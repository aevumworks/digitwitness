# GeoParquet WKB delivery: metadata is part of the data

An unchanged WKB coordinate sequence does not establish that its CRS
declaration survived. In [GeoParquet 1.1.0](https://geoparquet.org/releases/v1.1.0/#crs),
an absent per-column CRS field specifies the default longitude/latitude
CRS, while explicit null represents undefined CRS. Losing the entire
GeoParquet declaration is a separate failure.

This is a narrow direct-file receipt for trusted local GeoParquet 1.1
WKB files, not an implementation of the full geospatial specification.
It compares the primary geometry column, geometry-column roster and
per-column CRS declaration (missing, null, explicit JSON) plus exact
ordered geometry bytes and null positions. It does not interpret
coordinates, establish CRS equivalence, validate PROJJSON or WKB geometry
semantics, check every other metadata field, inspect general attributes,
or transform data. An explicit definition and an equivalent differently
encoded CRS are intentionally not treated as the same declaration.

```sh
python -m pip install pyarrow==25.0.1
python -B geoparquet_crs_receipt.py original.parquet delivered.parquet --require-approved-sha256 APPROVED_SHA256
```

The pin independently identifies the approved source. Exit 0 means the
covered declaration and geometry bytes agree; 1 means they differ;
2 means evidence unavailable (including incompatible schema or bounds).
A missing whole delivery metadata declaration is a mismatch when
geometry bytes remain inspectable. Files are read only, with hashes
checked before and after.

## Actual offline transport experiment

```sh
python -m pip install pandas==2.2.3 pyarrow==25.0.1
python -B geoparquet_crs_native.py
python -S -B -m unittest test_geoparquet_crs_receipt
```

36 actual synthetic files cover single and dual WKB columns, three
CRS declaration states, direct Arrow transport, generic pandas conversion,
explicit Arrow-backed schema restoration, two metadata variants and reversed
row order. Six generic pandas round trips preserve all geometry bytes but
lose the GeoParquet declaration. Six direct Arrow and six explicit schema
round trips pass. Eight intentionally changed per-column CRS declarations
retain identical geometry bytes but fail; four declaration no-op controls
pass. Six reversed-row controls preserve metadata but fail geometry-byte
acceptance.

[Captured observations](geoparquet-crs-observed.json). Three actual CLI controls return 0, 1, and 2, respectively, without changing either file. This evaluates
generic Arrow/pandas file conversion, not a GeoPandas or DuckDB defect.
