# Zero-baseline stacked area: missing data is not a hidden value

A masked value can appear in a stacked-area chart even though it should be
missing; the issue can contaminate the upper layers and distort the scale.
Motivation: [Matplotlib #32912](https://github.com/matplotlib/matplotlib/issues/32912).

This example derives each layer's cumulative bottom and top from independently
approved nonnegative integer values, with null for a missing sample. If a
missing sample occurs in a lower layer, all upper layers depending on it omit
that x position. Valid zero is not missing. Each contiguous valid run is
tracked independently so two runs with the same total vertices cannot be
silently bridged across a missing interval.

Two actual Matplotlib releases (3.10.8 and 3.11.2), three ordinary synthetic
layers, six mask patterns and two different hidden values (99 and -29)
were rendered with Agg. Three routes, twelve plots per route per version:

| Route | Correct plots | Wrong plots | Affected layers |
|---|---:|---:|---:|
| Masked arrays through stackplot | 2 | 10 | 24 |
| Missing values explicitly represented as NaN | 12 | 0 | 0 |
| Independent per-layer fill_between control | 12 | 0 | 0 |

Across both released versions, 72 actual plots, 20 wrong masked plots and
48 affected layers. The two no-mask controls per route/version agree.
The receipt independently compares per-path x support and bottom/top
vertex sets after drawing, excluding the CLOSEPOLY closure marker.
It is not a full geometric winding or pixel-equality test, nor a general
patch for Matplotlib. Its scope is positive/zero integer data, integer
horizontal sample indices and zero baseline; nonzero/wiggle baselines,
interpolation, negative valid samples and arbitrary paths are outside scope.

Run `python -S -B -m unittest test_masked_stack_area_receipt` for the
independent tests, or install one pinned Matplotlib version and NumPy
2.3.5 in an isolated environment and run `python -B masked_stack_area_replay.py`.
No real dataset, external service or model is needed.
