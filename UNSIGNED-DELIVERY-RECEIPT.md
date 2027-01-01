# Raw integer words can survive while their interpretation changes

Motivated by [xarray #12224](https://github.com/pydata/xarray/issues/12224).
The rioxarray 0.23.0/GDAL roundtrip on a small generated raster did
not reproduce the reported loss; this is a narrower xarray-only
writer experiment, not validation of the full upstream raster path.

Actual xarray 2026.12.0 and netCDF4 1.7.6 wrote 36 local generated
files: signed-to-unsigned and unsigned-to-signed declarations,
three storage widths, attrs/encoding placement, and no/fill/missing
metadata. A separate netCDF4 raw reader and xarray decoded read
were checked against integer modular arithmetic. Six encoding-only
cases without missing/fill metadata lost the declaration and
changed decoded values despite identical raw storage. The other
30 matched, including all attrs controls; no warnings were captured.

```sh
python -S -B unsigned_delivery_receipt.py unsigned-delivery-example.json
python -S -B -m unittest test_unsigned_delivery_receipt
```

The actual captured example exits 1. The receipt independently
checks declared storage dtype, marker, raw words and decoded numeric
values; exit 2 rejects invalid input. Scope: integer 8/16/32 bits,
ordered nonmissing values, no scaling, no storage conversion.
It is not a netCDF parser or a full CF compliance test; the input
is an explicit raw/decoded inventory. The supported native replay
uses `python -B unsigned_delivery_native.py`.
[Observed results](unsigned-delivery-observed.json).

## Compare the actual local files

Install xarray and netCDF4 in your own scientific Python
environment, then run:

```sh
python -B unsigned_delivery_file.py original.nc delivered.nc --variable v
```

This optional adapter reads one explicitly selected local integer
variable using two native readers, preserves file bytes, and
reports only issue categories and element counts. It also checks
shape and dimension order. It rejects scaled variables, masked
values, and unsupported types or size before acceptance. Use
trusted local netCDF files; it is not a general format validator.

In [12 actual file-pair controls](unsigned-delivery-file-observed.json)
four correct deliveries pass and eight altered deliveries fail,
including the same integer words and wrong interpretation, changing
word order, and changing the dimension name. The actual CLI result
agrees with the receipt and the files' SHA-256 values remain unchanged.
Replay using `python -B unsigned_delivery_file_native.py`.
