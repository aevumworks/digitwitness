# Fixed-width binary column delivery

[pandas #52617](https://github.com/pandas-dev/pandas/issues/52617) describes
a dtype distinction between construction and assignment. Equal visible
bytes do not imply equal dtype selection. Actual pandas 2.2.3 and 3.1.2
were exercised with invented fixed-width NumPy byte records, 1/4/8/16
bytes, including embedded zero bytes, zero padding and non-ASCII bytes.
All eight constructor paths selected the object column; all eight
assignment paths kept an S dtype and object-only selection omitted it.
Explicit selection of the approved binary column and known physical width
recovered all 16 record rosters exactly.

The dependency-free receipt compares exact physical hexadecimal records
by stable row ID and independently approved width. The helper
`physical(bytes_value, width)` restores known zero padding under that
specific fixed-width contract, not arbitrary logical byte lengths; once
the original logical length is lost it cannot be inferred. This is not a
general dtype fix, text encoding converter, or proof that pandas
should include fixed-width bytes in object-only selection.

```sh
python -S fixed_byte_roster.py examples/fixed-byte/plan.json examples/fixed-byte/declared.json --plan-sha256 d7a118b9303046bcf52543dfb12b8f3036af2c7d6cca952d346019125f42c5eb
```

The explicit-column control passes, the dtype-discovery sample is missing
all four row records. Exit 0 passes, exit 1 differs, exit 2 invalid prior
evidence. No file modification or native library is needed for review.
Reproduce with `python fixed_byte_native.py` on either pinned pandas.

## Actual Parquet delivery: require fixed-size binary explicitly

Native Arrow 25.0.1 and 27.0.0 exported 24 invented Parquet files across
three physical widths (4, 8, 16) and four construction methods. Inferred
binary from a NumPy fixed-width byte array kept only the prefix before an
embedded zero in the selected test row. Constructing from a logical
Python bytes list preserved the interior zero but omitted trailing zero
padding. These are representations with different declared contracts,
not a claim that every inferred binary conversion is defective.

The explicit fixed-size binary type applied to the NumPy source or to
explicitly padded byte records retained the full physical width in all
12 control files. The 12 inferred files failed the independently pinned
fixed-width contract. The actual Parquet receipt checks the explicit
column schema, exact width, stable row IDs and every record's physical
bytes, without altering the local file.

```sh
python fixed_byte_parquet.py examples/fixed-byte-parquet/plan.json examples/fixed-byte-parquet/fixed.parquet --plan-sha256 228afb2a835850647cc6a434ac3c31bbcd5368a2b0fca3613c714db1cf823a65
```

This optional direct-file reader requires PyArrow; the existing JSON
receipt remains dependency-free. The pinned actual inferred sample is
rejected. The tool does not establish arbitrary Parquet validity or
recover information already lost before export. It is meant for
trusted, bounded local two-column files under an independently approved
fixed-width contract.
