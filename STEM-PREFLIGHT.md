# Preflight numeric stem series before creating artists

For a batch chart with some missing groups, matching empty vectors deliberately
return `None`, not a fake zero or NaN series. Nonempty finite numeric vectors
are delegated to the real Matplotlib `Axes.stem`. Invalid numeric shape,
length, masks, nonfinite data, baseline or label are rejected before the draw.
This adapter is not a transaction around arbitrary plotting operations.

```python
from stem_preflight import draw_numeric_stem
series = draw_numeric_stem(ax, locations, heads, label="Series A")
if series is None:
    print("Series absent")
```

[Matplotlib issue #32919](https://github.com/matplotlib/matplotlib/issues/32919)
reports the empty-input exception. The native experiment also measures
the collection that remains after the exception. On each of Matplotlib 3.10.8
and 3.11.2, 256 repeated failures left 256 collections. The bounded adapter
skipped all 256 empty series and refused 32 invalid inputs with unchanged
artist inventories and data bounds; four nonempty controls matched native
marker coordinates, stem segments, baseline, labels and axes inventory.
The experiment covers vertical/horizontal orientations and existing plots;
it does not establish rendering equality or general rollback.

Run with installed NumPy and Matplotlib:
```sh
python -B stem_preflight_replay.py
```
The version-specific observed JSON files record exact measured counts.
