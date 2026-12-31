# Numeric ticks can be correct at the wrong places

[Matplotlib issue #32886](https://github.com/matplotlib/matplotlib/issues/32886)
reports secondary axes that do not follow their nonlinear parent scale.
A native Agg study uses synthetic values, both axes, both axis directions,
two mappings (2x and 2x+7), and two resolutions (80 and 160 DPI).
The numeric positions are read from the visible major-tick line artists
after the canvas draws, not inferred from the intended label.

Each of Matplotlib 3.10.8 and 3.11.2 (NumPy 2.3.5) was tested in 80
scenarios. The independent expected coordinates use the declared parent
scale, limits and pixel bounds. Linear and log controls passed all 32
scenarios per version; symlog, asinh and logit each failed all 16.
The largest observed symlog displacement was 215.228571 px. A manually
positioned same-scale twin with fixed secondary labels matched all 80
scenarios per version; that control is static, not an implementation of
linked automatic secondary axes.

## Check captured tick coordinates without Matplotlib

An independently approved plan specifies scale, parent limits in display
order, ascending display pixel bounds, selected parent/secondary numeric
pairs, and a tolerance (0–10 pixels). The fixed supported scale choices
are linear, base-10 log, symlog (base 10, linthresh/linscale 1), asinh
(linear width 1), and logit. Use a coordinate origin/direction consistent
with the plan.

```json
{"scale":"log","parent_limits":[1,100],"display_bounds_px":[20,220],"anchors":[{"parent_value":10,"secondary_value":20}],"tolerance_px":0.5}
```

Capture the intended tick set's actual numeric values and centers from
the rendered artist. Example observed JSON:

```json
[{"secondary_value":20,"center_px":120}]
```

```sh
python -S -B axis_alignment_receipt.py approved.json observed.json --require-plan-sha256 SHA256
python -S -B -m unittest test_axis_alignment_receipt
```

Exit 0 means the selected tick roster and coordinate tolerance match,
1 means mismatch, 2 means unavailable or invalid evidence. No graph is
modified or rendered by the receipt. Independent approval and capture
are required. This verifies numeric artist locations, not the actual
formatted label text, raster ink, axis scale configuration, chart
semantics, or all ticks outside the selected set.

```sh
python -m pip install matplotlib==3.11.2 numpy==2.3.5
python -B matplotlib_axis_replay.py
```

Pinned native CI compares the categorical verdicts and allows only a
small 0.00001 px difference in the displayed diagnostic maximum. This is
a research replay and not an upstream Matplotlib fix.

## Build an explicitly checked fixed secondary axis

The optional Matplotlib helper now exposes the static twin control for
application code. It verifies the existing parent against the approved
scale model and anchor coordinates, creates a twin with the same known
scale and limits, fixes positions in parent coordinates, and displays
the explicit secondary labels. It draws and checks actual visible tick
centers and label text before returning. On failure it removes its new
twin; it does not replace the existing parent chart.

```python
from fixed_secondary_axis import add_fixed_axis, check_fixed_axis

anchors = [{"parent_value": x, "secondary_value": 2*x}
           for x in [-50, -1, 0, 1, 10, 50]]
# ax already has symlog (base 10, linthresh/linscale 1), limits -100..100.
twin, receipt = add_fixed_axis(ax, "x", "symlog", [-100, 100], anchors)
assert receipt["accepted"]
# After resizing or before exporting:
assert check_fixed_axis(ax, twin, "x", "symlog", [-100, 100], anchors)["accepted"]
```

Use `"y"` for a right-side twin. The helper handles the five supported
fixed scale models, reversed limits, and explicit distinct anchors.
It deliberately does **not** link future pan/zoom or automatic locators:
if limits, tick values, labels or checked geometry change, verify again
or rebuild. The scale model is checked at selected anchors (not all
points). The native replay calls this actual helper on all prior
80 scenarios per version, including physical tick and label checks,
and independently rejects altered labels and stale limit approval.
