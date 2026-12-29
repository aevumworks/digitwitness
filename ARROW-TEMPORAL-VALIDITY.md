# An owned temporal NumPy copy does not preserve independent Arrow validity

Arrow stores validity independently of fixed-width values. NumPy temporal
arrays reserve signed int64 minimum (M) for NaT. This experiment is about
the **physical representation boundary**, not an upstream bug or invalid
ordinary dates. The original ownership adapter remains unchanged.

For source words [M, M, M+1, 7], three Arrow masks (valid positions shown)
produce the same NumPy words [M, M, M+1, 7]: [1,0,1,1], [0,1,1,1], and
[1,1,1,1]. The first two have the same count of nulls but different
locations; no amount of copying the temporal NumPy projection recovers
that distinction. A fourth control has only a null M and ordinary valid
values, and round-trips correctly.

Native Arrow 22.0.0, 25.0.1 and 27.0.0 with NumPy 2.3.5, all eight
timezone-naive timestamp/duration units (s/ms/us/ns), whole arrays,
offset slices and two chunks: 96 controlled cases per version. Across
288 cases, 216 native and 216 independently owned temporal NumPy
round-trips change validity. All 288 explicit int64-word + Boolean-validity
sidecars restore the expected valid payloads and exact masks. There are
72 three-way collisions across the versions. The opt-in strict
`needs_validity` predicate identifies all 216 lossy cases in this fixture.

The sidecar copies the same-width physical integer buffer, uses the
Arrow validity bitmap to build an independent element-aligned mask,
and canonicalizes unspecified null-slot words to zero. Reconstruction
creates masked int64 then views it as the original temporal type; it
never asks NumPy temporal NaT conversion to reconstruct validity.
Actual source and sidecar mutations in both directions also confirmed
isolation in the controlled single-array case. This does not prove
concurrent mutation safety. The restored Arrow array may share the
sidecar's integer buffer; callers must treat that sidecar as immutable
while using the restored Arrow view.

```sh
python -S -B -m unittest test_arrow_temporal_validity
python -B arrow_temporal_validity_replay.py
```

The helper is opt-in for nonempty timezone-naive fixed-width timestamp
and duration arrays up to one million elements, not a replacement for
arbitrary Arrow conversion. Validate ownership and validity separately.
Do not infer missingness retrospectively from projected temporal bytes.

Format reference: [Arrow validity bitmaps](https://arrow.apache.org/docs/format/Columnar.html#validity-bitmaps).

## Independently check a delivered temporal array without Arrow

The fixed plan contains 24 named four-word cases spanning timestamp and
duration ns, whole/offset/chunked layout, and the four masks above.
The three actual Arrow versions produced byte-identical captures for
each route. Each captured owned-temporal round-trip matches 6/24;
each explicit sidecar matches 24/24. Physical int64 words are canonical
decimal strings, so the JSON does not depend on binary64 number parsing.

```sh
python -S -B arrow_temporal_review.py examples/arrow-temporal-plan.json examples/arrow-temporal-owned.json --require-plan-sha256 7d5a8229bb122abe8b5fb478098c05bcbbac791027bd36b3a24dbc3df5f681f3
python -S -B arrow_temporal_review.py examples/arrow-temporal-plan.json examples/arrow-temporal-sidecar.json --require-plan-sha256 7d5a8229bb122abe8b5fb478098c05bcbbac791027bd36b3a24dbc3df5f681f3
```

The first command returns 1 (different), the second 0 (match), invalid
or stale input returns 2. The exact named roster, independently approved
plan hash, temporal type, length, per-position validity, and payload at
valid positions all matter. Null-slot payload is unspecified and not
compared. The report does not certify provenance of a supplied capture.
The reviewer limits inputs to 2 MiB, 128 cases and 10,000 physical
words per case; the native capture script is only for the four-word
synthetic plan. No Arrow/NumPy installation is necessary for the review.
