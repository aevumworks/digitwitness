# Error-bar label ownership

A chart can have the right bar heights and exact error-bar segments,
but still attach a value label to another bar's error endpoint.
This is a numerical geometry problem, not a visual preference.
Motivation: [Matplotlib #32846](https://github.com/matplotlib/matplotlib/issues/32846).

Actual Matplotlib 3.10.8 and 3.11.2 artist experiments vary vertical/
horizontal bars, 3/7/9 bars, four error selections, asymmetric error
magnitudes, nonzero bases, and positive/mixed lengths. Each version
creates 48 chart configurations. All 48 actual error segment rosters
match independently calculated source coordinates, but 36 layouts
misplace 148 label anchors per version. Explicit source-derived
annotation anchor coordinates match all 48 controls without changing
the label strings. That is 96 actual artist cases and 296 misplaced
anchors; this is **not** a raster, text-layout or screen-render test.

![Actual Matplotlib 3.10.8 chart: native label above the wrong bar, then source-derived control](examples/bar-error-label-comparison.svg)

The synthetic comparison is a separate rendered illustration of the coordinate experiment (not a raster-accuracy claim). Generate it with `python -B bar_error_label_figure.py --out comparison.svg`. A separate offline SVG check measures the shared scale directly from tick text and compares all four pairs of actual exported annotation coordinates: B moves down 58.622087 SVG units, C moves up 13.528174, A/D remain unchanged. Run `python -S -B bar_error_label_svg.py examples/bar-error-label-comparison.svg`. The illustrated SVG is byte-pinned; no claim of all rendered fonts or raster alignment is made.

## Verify chart data coordinates before delivery

Approve an explicit JSON plan (one example shown):

```json
{"orientation":"vertical","bars":[{"center":0,"base":0,"value":10,"error":[1,1]}]}
```

The expected annotation data-coordinate pair is `[0,11]`.
Each record specifies bar center, base, nonzero signed length and
optional asymmetric error magnitudes `[lower,upper]` for that bar.
Use null for a bar without an error artist. The observed file is an
ordered list of actual annotation `xy` pairs, independent of label
text or arbitrary artist order. This scope requires distinct centers.

```sh
python -S -B bar_error_label_receipt.py plan.json anchors.json --plan-sha256 APPROVED_SHA256
```

Exit 0 matched, 1 different, 2 unavailable. The receipt checks actual
coordinates at 1e-9 absolute tolerance and reports changed positions,
extra or missing labels. It does not infer user intent from the chart,
modify files, or certify pixel positioning, overlapping labels or
axis-transform rendering.

```sh
python -S -B -m unittest test_bar_error_label_receipt
python -B bar_error_label_native.py
```

Both native captures are byte-pinned. The local stdlib suite adds
200 seeded coordinate rosters and actual file CLI controls.

## Optional native anchor correction

For supported Matplotlib edge labels, the optional in-memory adapter uses
explicit source geometry rather than assigning sparse error segments by
ordinal. Call `repair_anchors(container, annotations, plan)` from
`bar_error_label_adapter` after `ax.bar_label(container)`. It validates
actual rectangles, selected error segments and unique data-coordinate
annotation owners before changing any label anchor. Reordered annotation
sequences are accepted by their cross-coordinate. It does not change bar
values, error geometry or label text. Stale plans and ambiguous owners
are rejected without changing the anchors. The same 96 native experiments
now exercise this adapter, and the independent anchor receipts stay
identical. The adapter is not a general layout engine.
