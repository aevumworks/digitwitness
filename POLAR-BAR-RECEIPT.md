# Polar bar missing-data and identity receipt

A missing observation and a genuine zero can produce identical pixels. Silently replacing null with zero, or compressing angles and colors after filtering, may make a chart look reasonable while changing its meaning.

Approve a row roster before rendering, with each row's ID, radians (theta), width, nonnegative radial bottom, nullable height, and lowercase six-digit color:

```json
[{"id":"actual-zero","theta":0.5,"width":0.4,"bottom":0,"height":0,"color":"#aa0011"},
 {"id":"missing","theta":1.5,"width":0.4,"bottom":0,"height":null,"color":"#0011aa"}]
```

`prepare()` retains finite heights at the original approved theta, width, bottom and color, including zero. Keep the approved category/tick roster separate so missing slots remain visible in the layout. Capture actual renderer patch IDs and geometry into an observed list and review against the approved input. The diagnostic cannot authenticate whether a caller fabricated the observations.

```sh
python -S -B polar_bar_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_polar_bar_receipt
```

Exit 0 match, 1 wrong identity/geometry/order, 2 invalid input. This narrow version supports null heights only, nonnegative radial geometries, solid RGB colors, and a bounded roster. It does not regenerate ticks or claim universal polar layout support.

## Native Agg experiment

Matplotlib 3.10.8 and 3.11.2 each rendered 32 approved input rosters, all sixteen missingness masks over four distinct angular positions with two radial bottoms. Four rendering routes per roster total **128 actual renders/version**:

- Finite-only batched bars matched independently drawn individual finite bars in every pixel and passed all 32 identity receipts.
- Zero substitution produced identical pixels in all 32 rosters, but 30 rosters had missing values and all 30 were rejected for manufacturing extra zero-height observations.
- Compacting surviving rows into the leading angular/color slots was rejected in 22 rosters; it still rendered identical pixels in 12, including some with only invisible zero bars shifted.

Pixels are compared within the same engine version, not against a cross-platform raster hash. All-null controls retain the ticks but no bars. This was motivated by [Matplotlib's ordinary missing-value chart discussion](https://github.com/matplotlib/matplotlib/issues/32884); the experiment tests explicit finite filtering and semantic acceptance, not a patch to the renderer.

```sh
python -m pip install matplotlib==3.11.2 numpy==2.3.5
python -B polar_bar_replay.py
```
