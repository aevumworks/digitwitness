# Streamplot color-range acceptance

A vector-field visualization can have correct geometry while its color
mapping is wrong. An unscaled normalization instance may lock to a
single first-arrow value rather than the intended data range.
Motivation: [Matplotlib #32913](https://github.com/matplotlib/matplotlib/issues/32913).

Three synthetic, positive scalar fields and matching uniform flow vectors,
two normalization types (linear and log) and five initialization routes
were evaluated on actual released Matplotlib 3.10.8 and 3.11.2 using Agg.
The expected bounds come from the complete input field and declared
overrides. Actual arrow facecolor rosters are compared to a separately
created explicitly bounded plot, not just the normalization object's range;
we check the range both before and after drawing.

Both releases yielded the same aggregate (six cases per route):

| Route | Range wrong | Arrow color roster differs | Collapsed range |
|---|---:|---:|---:|
| Unscaled norm | 6 | 6 | 6 |
| Lower bound only | 6 | 6 | 0 |
| Upper bound only | 6 | 6 | 0 |
| Explicit full data bounds | 0 | 0 | 0 |
| Pre-autoscale on full field | 0 | 0 | 0 |

Across both versions, 60 plots, 36 wrong ranges and 36 arrow color roster
differences. All fully unscaled cases display a single arrow color. The
independent check distinguishes legitimate constant-valued data from a
collapsed nonconstant range. Pre-autoscaling is a local controlled comparison,
not an upstream patch or a guarantee for other artist types.

Run `python -S -B -m unittest test_streamplot_norm_receipt` or install the
desired released Matplotlib with NumPy 2.3.5 and run
`python -B streamplot_norm_replay.py` in an ordinary isolated environment.
The receipt supports finite, nonempty scalar arrays and positive values
for logarithmic normalization, with optional explicit endpoints. Masks,
nonfinite data, arbitrary transforms and perceptual rendering are not
covered. No actual scientific dataset is required.
