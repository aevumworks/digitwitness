# Null placement and unsigned 64-bit columns

An independent 60-case matrix on both pandas 2.2.3 / Arrow 25.0.1
and pandas 3.1.2 / Arrow 27.0.0 shows an important boundary:
with the same small integer roster, only the trailing-null cases
change values during direct casting (8/60 change). The default
NumPy intermediary changes 24/60; the Python scalar-list bridge
preserves all 60. These are fixture-specific results, not a
universal guarantee about null placement. Reports include the
exact installed versions: [2.2.3](arrow-null-placement-223.json)
and [3.1.2](arrow-null-placement-312.json).

Use the separate unsigned buffer adapter for plain Arrow uint64,
including values up to 2**64 - 1. It preserves the existing
signed-only entry point and validates 1,360 additional offset /
chunk combinations, including copy isolation.

```python
from arrow_int64_exact import exact_unsigned_integer_array
safe_unsigned = exact_unsigned_integer_array(arrow_uint64_column)
```

Run `python -m examples.arrow_null_placement_replay` and
`python -m examples.arrow_int64_exact_checks` in a pinned pandas /
NumPy / PyArrow environment. The adapter does not cast arbitrary
Arrow types or modify input. This is receiver-side conversion and
reproduction; the original issue already has a contributor assigned.
