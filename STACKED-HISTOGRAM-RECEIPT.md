# Stacked histogram geometry receipt

[Matplotlib #32901](https://github.com/matplotlib/matplotlib/issues/32901)
reports that a nonzero `bottom` changes stacked bar geometry. We reproduced
the failure on independent invented sample groups, four bins and explicit
per-bin weighted and unweighted totals. We calculate the counts without using
Matplotlib, preserve layer order and require each patch origin to equal the
approved baseline plus previous layer counts, and its signed extent to equal
its own layer count.

## Native evidence

Two actual Matplotlib versions (3.10.8 and 3.11.2, NumPy 2.3.5, Agg).
Per version: 40 histogram invocations (vertical/horizontal, bar/barstacked,
five baseline policies, weighted/unweighted), each with 12 rectangles.
The returned cumulative counts agree for every chart.

| Version | Correct geometry | Different geometry | Wrong patches | Negative extents |
| --- | ---: | ---: | ---: | ---: |
| 3.10.8 | 16/40 | 24/40 | 264 | 36 |
| 3.11.2 | 16/40 | 24/40 | 264 | 36 |

The 16 zero/None-baseline controls agree each time. Positive, negative and
per-bin nonzero baselines disagree in every tested orientation/weight type.
Separately constructed `bar` or `barh` controls (80 across both versions)
match all expected origins and extents. These are finite synthetic controls,
not a claimed prevalence for arbitrary plots. We inspect actual patch
coordinates, not visual pixel similarity or automatic chart interpretation.

```sh
python -m pip install matplotlib==3.11.2 numpy==2.3.5
python -B stacked_histogram_replay.py
```

## Replay captured geometry without Matplotlib

Run `python -S -B try_stacked_histogram.py` from the source directory.
It checks all 80 captured native chart geometries against independently
computed counts from the pure fixture, then exercises 18 CLI verdicts
including reorder, missing and duplicate patches, and bad approval pins.
The trial reads exact pinned observed reports and never rerenders a plot.
Source and receiver files are unchanged; no NumPy, Matplotlib or network
access is required.

## Apply to your actual observed chart geometry

Save a reviewed JSON plan with named bins, decimal-string baselines, ordered
layers (each with counts for every bin), and absolute tolerance:

```json
{"bins":[{"id":"a","baseline":"2.5"}],"layers":[{"id":"g1","counts":[{"bin":"a","count":"2"}]},{"id":"g2","counts":[{"bin":"a","count":"1.5"}]}],"absolute_tolerance":"0"}
```

Capture the actual bar/patch geometry from the plotting program, using
`origin` and signed `extent` in the count direction, e.g.:

```json
[{"layer":"g1","bin":"a","origin":"2.5","extent":"2"},{"layer":"g2","bin":"a","origin":"4.5","extent":"1.5"}]
```

Keep the approved plan's SHA-256 independently, then run:

```sh
python -S -B stacked_histogram_receipt.py approved.json received.json --plan-sha256 PIN
```

The independent standard-library receipt checks exact rational decimal values
within the explicit tolerance, identifies missing/extra/duplicate patch IDs,
and refuses any negative extent (counts are nonnegative in this contract).
Exit 0 is a match, 1 is a discrepancy and 2 is invalid or unavailable evidence.
No chart is rendered, edited or repaired by the verifier. The user must supply
approved bin totals and actual geometry; this does not certify arbitrary
plots, density histograms, signed weights, styling, bin edges or pixels.
