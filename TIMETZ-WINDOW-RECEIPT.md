# Did a window median use the declared UTC ordering?

[DuckDB issue #31205](https://github.com/duckdb/duckdb/issues/31205) motivates
this independent receipt. A full odd-sized centered window has a single
middle UTC coordinate; at fraction 0.5, the three median/quantile methods
must agree under that explicit contract.

Actual DuckDB Python releases 1.5.6 and 2.0.1: 48 invented rosters per
version, 144 complete frames per version, each three result coordinates.
Only complete odd frames (3, 5 or 7 samples) are scored.

| Version | Direct TIMETZ windows wrong | Same-frame aggregate wrong | UTC TIME windows wrong |
|---|---:|---:|---:|
| 1.5.6 | 50/144 | 50/144 | 0/144 |
| 2.0.1 | 50/144 | 0/144 | 0/144 |

Every wrong row had three wrong coordinates. The 2.0.1 aggregate alone
is not sufficient evidence that the window is right. Explicit
`CAST(timezone('UTC',t) AS TIME)` before the window matched every
approved coordinate in both versions. This is a measured result for
same-day, linear UTC clocks with explicit numeric offsets, integral
microseconds, complete centered odd windows and no nulls. It is not a
claim for midnight crossings, circular statistics, even frames,
arbitrary percentiles or offset identity of ties.

## Independent file acceptance

The independently prepared ordered labels represent actual input order;
the radius defines the complete windows. Results are keyed by zero-based
row and contain named median, continuous and discrete time labels.
Normalize output TIME with an explicit Z suffix only when it is known
to represent UTC. The receipt compares UTC coordinates, not presentation
offsets. It rejects missing/extra rows, invalid labels and bad plan pins.

```sh
python -S -B timetz_window_receipt.py examples/timetz-window/plan.json examples/timetz-window/native-normalized.json --plan-sha256 e578f9b01ebef147622e458df032fa6f69c2fc2784cc922a0314fbcfedc91fe3
python -S -B timetz_window_receipt.py examples/timetz-window/plan.json examples/timetz-window/native-direct.json --plan-sha256 e578f9b01ebef147622e458df032fa6f69c2fc2784cc922a0314fbcfedc91fe3
```

First exits 0, second 1; invalid/unavailable evidence exits 2.
Source and delivered files remain unchanged. For exact native captures,
install the corresponding pinned DuckDB release and run
`python -B timetz_window_native.py`; the CI compares bytes.
