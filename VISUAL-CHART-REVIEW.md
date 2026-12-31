# One offline gate for three chart artist contracts

A chart batch can look plausible while losing data, using the wrong color
range or orienting labels incorrectly. DigitWitness provides independent
receipts for finite [streamplot color bounds](STREAMPLOT-NORM-RECEIPT.md),
[zero-baseline stacked-area support](MASKED-STACK-AREA-RECEIPT.md) and
[center-relative pie labels](PIE-LABEL-RECEIPT.md). This adapter exposes them
through one read-only JSON gate without installing the plotting library.

The approved plan is `{"charts":[...]}`. Each chart has a unique `id`,
`kind` and `approved` object. The observed file is a list whose entries
have the same unique `id`, `kind` and an `observed` value.

| Kind | Approved fields | Observed value |
|---|---|---|
| stream-norm | values, mode, vmin, vmax | two observed numeric bounds |
| stack-area | layers (nonnegative integers or null) | per-layer list of paths, each a list of [x,y] vertices with closure marker omitted |
| pie-label | weights, center, radius, distance, start, ccw, rotate | ordered label records: position, ha, va, rotation |

The source plan must come from independently approved intent, not from the
rendered chart itself. Each narrow receipt retains its documented limits.
A missing or extra chart ID is a discrepancy; duplicate identity or malformed
evidence is unavailable (not a pass). Reordered chart records are accepted.
Maximum 128 cases and 8 MiB per JSON.

```sh
python -S -B visual_chart_review.py approved.json observed.json --plan-sha256 APPROVED_DIGEST
```

Exit 0 means all approved cases match and the roster is complete, 1 indicates
a discrepancy, 2 unavailable/invalid evidence. This gate does not create,
alter or interpret chart images; it checks supplied artist observations.

For actual local producer examples, run `python -B visual_chart_native_trial.py`
with Matplotlib 3.11.0 or 3.11.2 and NumPy 2.3.5. On each version three native
wrong artists are detected in the mixed chart batch and three explicit
independent controls pass; six CLI calls per version cover reordered,
missing, stale-pin and duplicate evidence, original input bytes unchanged.
No external services or real datasets. Run the dependency-free tests with
`python -S -B -m unittest test_visual_chart_review`.

## Replay two actual native captures without Matplotlib

```sh
python -S -B try_visual_chart_review.py
```

This command checks two SHA-pinned captures of the actual Matplotlib 3.11.0
and 3.11.2 artists (original bad charts and controlled charts), with the
separate source intent preserved. It writes temporary JSON and invokes the
actual public review CLI, not precomputed verdicts. Floating-point artist
coordinates are recorded to nine decimal places; the receipt retains its
declared comparison tolerances. No drawing, Matplotlib or NumPy is needed
for the replay.

Twenty CLI outcomes: four matching controls including reordered charts,
ten discrepancies including isolated errors for each of the three chart
kinds and missing chart IDs, six unavailable results for stale approval,
duplicate IDs or wrong chart kind. Both native capture files and all
temporary inputs remain unchanged. The trial record is
`visual-chart-trial-observed.json`; generate the native captures separately
using `python -B visual_chart_native_trial.py --capture`.
