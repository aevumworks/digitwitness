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
