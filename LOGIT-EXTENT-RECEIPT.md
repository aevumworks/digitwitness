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
