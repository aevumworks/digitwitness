# Preserve the measurable probability tails on logit charts

[Matplotlib #32874](https://github.com/matplotlib/matplotlib/issues/32874)
reports a draw failure when autoscaling rounds the upper limit to 1.
Binary64 probabilities exactly equal to 0 or 1 have no finite logit;
pretending they are interior values would change the data.

`logit_extent` produces an explicit range containing every supplied
interior probability, counts exact endpoint observations separately,
and never mutates input data. It accepts finite Python numeric
probabilities with at least two distinct interior values. It does not
extrapolate tails, infer missing probability precision, handle all-equal
inputs, or certify chart rendering outside the tested range.

```python
from logit_extent_receipt import logit_extent
p = [1e-20, 0.5, 1.0]
plan = logit_extent(p)
ax.plot(p)
ax.set_yscale('logit')
ax.set_ylim(plan.lower, plan.upper)
print(plan.zeros, plan.ones)  # disclose endpoints separately
```

The native study runs Agg canvas draws for local invented probabilities,
changing the smallest positive value, presence of a rounded-one endpoint,
and presence of zero. It retries with the explicit extent, checking
all interior probabilities fit and the line data are unchanged.
Across each of Matplotlib 3.10.8 and 3.11.2, 8 of 28 native draws failed; all 56 explicit-extent draws passed.

```sh
python -S -B -m unittest test_logit_extent_receipt
python -B logit_extent_native.py
```

Captures: [3.10.8](logit-extent-3108-observed.json),
[3.11.2](logit-extent-3112-observed.json).

## Export an actual chart with endpoint omissions disclosed

The sample contains 203 invented normal-CDF and endpoint values: 183
interior samples, one exact zero and 19 exact ones. The exporter leaves
endpoint gaps in the plotted series (no interpolation across an omitted
row), verifies that original interior values are represented exactly in
the artist, checks visible in-range axis text bounds, decodes the staged
960 × 540 PNG, and publishes only to a new destination. The JSON receipt
binds the approved source bytes, PNG bytes, row indices of endpoints and
actual axis limits. No original file is modified. A receipt is not proof
of cross-platform raster identity; fonts and rendering may vary.

![Rendered sample probability chart](examples/logit-probability-chart/normal-cdf.png)

```sh
python -B logit_chart_export.py examples/logit-probability-chart/normal-cdf.json my-chart.png --source-sha256 76e61b5d05524f4b5f3ac1b751db29e815b95ea65fa365ae9f385743b38c448f
python -B verify_logit_chart_export.py
```

[Source](examples/logit-probability-chart/normal-cdf.json) ·
[Published sample receipt](examples/logit-probability-chart/normal-cdf-receipt.json).
