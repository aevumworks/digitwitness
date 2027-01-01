# Explicit ordered-basis cross products

A cross product is orientation-dependent: sorting named vector
components can flip the sign. The practical risk is silently reversing
the direction of a geometric or scientific vector. Motivation:
[xarray #12170](https://github.com/pydata/xarray/issues/12170).

Actual xarray 2026.9.0 and 2026.12.0 experiments cover all six orders of
three labels, full-vector controls, and each missing component in one
operand. Under the **explicit** interpretation that an omitted component
is zero, 18 of 42 native calls per version give the wrong direction,
54 wrong component values. Explicitly reindex both operands in the
approved basis before crossing; all 42 controls per version pass.
The independent oracle uses integer determinant arithmetic, not xarray.

Optional native adapter:

```python
from ordered_cross_receipt import cross_on_basis
result = cross_on_basis(left, right, "component", ["lon","lat","z"])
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
