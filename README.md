# DigitWitness

[Portable exact CSV addition](NULLABLE-ADD-CSV.md): merge two nullable integer spreadsheets by explicit row and column IDs without rounding large integers or overwriting an existing result.
[Extended-year timestamps](EXTENDED-YEAR-INDEX.md): construct and verify actual fixed-offset microsecond indexes without silently substituting the original year.

[Classifier threshold CSV trial](CLASSIFIER-THRESHOLD-RECEIPT.md#try-actual-captured-csvs-without-installing-sklearn): replay twelve actual native threshold deliveries without installing sklearn.

[Wall-clock label acceptance](WALLCLOCK-RECEIPT.md): native DuckDB timestamps can preserve the instant while rendering the wrong requested local zone.

**Find where a number, identity or row first changed, even when a report looks right.**

An offline collection of small, independently reproducible data-delivery checks. Use it to compare an approved original against a receiver's actual output instead of trusting row counts, successful exports or matching screenshots.

## Start here

Clone or download the source. The Python trials below use only the standard library (Python 3.12 recommended); the JavaScript trial uses Node.js 24 with full ICU. No package installation, API account, or private data is needed.

```sh
git clone https://github.com/aevumworks/digitwitness.git
cd digitwitness
python -S -B try_group_delivery.py
```

The fictional trial shows why matching group sums can hide incorrect member assignment. A wrong-membership report passes an aggregate-only check, then fails the independent membership check. The source files are unchanged.

Try the small offline data kit with `python -S -B try_data_kit.py`: a real captured duration error, a same-count CSV identity swap, and a recorded hierarchical CSV cell loss are rejected by the portable application. [Build and use the eight-command kit](DATA-KIT.md); no installation or API key. Other native experiments remain available in source.

## Choose the failure you need to investigate

| Problem | Run from the repository | Apply to your data |
| --- | --- | --- |
| Joined totals match globally but belong to the wrong group | `python -S -B -m unittest test_keyed_join_aggregate_receipt` | [Join aggregate receipt](KEYED-JOIN-AGGREGATE-RECEIPT.md) |
| Mixed integer/float join keys match the wrong source row | `python -S -B -m unittest test_mixed_numeric_join` | [Exact mixed numeric join receipt](MIXED-NUMERIC-JOIN-RECEIPT.md) |
| A scalar left-join SUM fails despite valid integer inputs | `python -S -B -m unittest test_scalar_join_sum_receipt` | [Exact scalar SUM](SCALAR-JOIN-SUM-RECEIPT.md) |
| SQL filter simplification preserves count but changes selected IDs | `python -S -B try_predicate_filter.py` | [Predicate filter receipt](PREDICATE-FILTER-RECEIPT.md) |
| The same returned enum label belongs to a different application domain | `python -S -B -m unittest test_enum_domain_receipt` | [Enum domain receipt](ENUM-DOMAIN-RECEIPT.md) |
| Recurring events move or overlap while keeping their original occurrence ID | `python -S -B -m unittest test_occurrence_receipt` | [Calendar occurrence identity](OCCURRENCE-RECEIPT.md) |
| Ordinary event logs change shape or lose identity after import | `python -S -B -m unittest test_event_log_receipt` | [Event log receipt](EVENT-LOG-RECEIPT.md) |
| Local dataset identity should survive relocation, not content changes | `python -S -B dataset_source_key_trial.py` | [Dataset source key](DATASET-SOURCE-KEY.md) |
| Group metadata leaves null counts unknown | `python -S -B -m unittest test_null_count_interval_receipt` | [Null-count interval receipt](NULL-COUNT-INTERVAL-RECEIPT.md) |
| WKB geometry bytes match but CRS metadata changes | `python -B geoparquet_crs_native.py` (optional PyArrow/pandas) | [GeoParquet CRS receipt](GEOPARQUET-CRS-RECEIPT.md) |
| Logarithmic axis boundaries jump by a full power | `python -S -B -m unittest test_log_power_receipt` | [Exact log-power receipt](LOG-POWER-RECEIPT.md) |
| Literal dotted Parquet names collide with nested field paths | `python -B -m unittest parquet_literal_native_checks` (requires PyArrow) | [Literal column projection](PARQUET-LITERAL-PROJECTION.md) |
| A Parquet table keeps its row count but gains an unapproved column or changes row order | `python -S -B -m unittest test_ordered_table_receipt` | [Ordered table receipt](ORDERED-TABLE-RECEIPT.md) |
| Appended rows have the right total but wrong amounts per ID | `python -S -B -m unittest test_appender_row_receipt` | [Appender row receipt](APPENDER-ROW-RECEIPT.md) |
| Directed route and quoted cost disagree | `python -S -B -m unittest test_directed_route_receipt` | [Directed route receipt](DIRECTED-ROUTE-RECEIPT.md) |
| Identical graph values produce different shortest paths | `python -S -B -m unittest test_shortest_path_receipt` | [Shortest-path receipt](SHORTEST-PATH-RECEIPT.md) |
| A serialized duration silently changes units | `python -S -B try_duration_unit.py` | [Duration-unit receipt](DURATION-UNIT-RECEIPT.md) |
| A safe Arrow cast silently loses numeric precision | `python -S -B -m unittest test_arrow_float_narrowing_receipt` | [Exact float-narrowing receipt](ARROW-FLOAT-NARROWING-RECEIPT.md) |
| Repeated fixed-offset timestamp conversion retains allocation blocks | `python -B fixed_offset_memory_suite.py` (requires PyArrow) | [Fixed-offset conversion](ARROW-FIXED-OFFSET-CONVERSION.md) |
| Empty Arrow projection loses logical rows | `python -S -B -m unittest test_arrow_empty_projection_receipt` | [Zero-column IPC cardinality](ARROW-EMPTY-PROJECTION-RECEIPT.md) |
| Padded-batch active token outputs differ from standalone | `python -S -B try_padding_output.py` | [Padded output receipt](PADDING-OUTPUT-RECEIPT.md) |
| Future-only token changes alter a declared causal prefix | `python -S -B try_causal_prefix.py` | [Causal prefix receipt](CAUSAL-PREFIX-RECEIPT.md) |
| A chart batch hides wrong colors, masked values or rotated labels | `python -S -B try_visual_chart_review.py` | [Combined chart artist gate](VISUAL-CHART-REVIEW.md) |
| A joined CSV has the right count but wrong source records | `python -S -B csv_left_join_trial.py` | [Two-source CSV join receipt](NULL-LEFT-JOIN-RECEIPT.md#apply-directly-to-two-source-csvs-and-a-delivered-join-csv) |
| A violin plot includes excluded samples | `python -S -B -m unittest test_masked_violin_receipt` | [Masked violin receipt](MASKED-VIOLIN-RECEIPT.md) |
| Finite binary64 range makes histogram binning fail | `python -S -B -m unittest test_equal_width_binary64` | [Exact equal-width bins](EQUAL-WIDTH-BINARY64.md) |
| Histogram counts match but stacked bars move or invert | `python -S -B try_stacked_histogram.py` | [Stacked histogram geometry receipt](STACKED-HISTOGRAM-RECEIPT.md) |
| Streamgraph thickness matches but baseline shifts | `python -S -B -m unittest test_weighted_wiggle_receipt` | [Weighted-wiggle band receipt](WEIGHTED-WIGGLE-RECEIPT.md) |
| In-place array output has the right identity but wrong values | `python -S -B -m unittest test_concat_snapshot_receipt` | [Snapshot output receipt](CONCAT-SNAPSHOT-RECEIPT.md) |
| Boolean slice admits a mode without enough valid rows | `python -S -B -m unittest test_boolean_mode_receipt` | [Boolean mode receipt](BOOLEAN-MODE-RECEIPT.md) |
| ONNX prefixing changes branch reference ownership | `python -S -B -m unittest test_onnx_branch_binding_receipt` | [ONNX branch binding](ONNX-BRANCH-BINDING-RECEIPT.md) |
| Standardization silently returns zero or inaccurate scores | `python -S -B -m unittest test_zscore_receipt` | [Standardization receipt](ZSCORE-RECEIPT.md) |
| Nested compound field update fails or changes sibling fields | `python -S -B -m unittest test_compound_field_receipt` | [Compound field receipt](COMPOUND-FIELD-RECEIPT.md) |
| HDF5 read/write reorders selected indices | `python -S -B -m unittest test_hdf5_index_receipt` | [HDF5 selection receipt](HDF5-INDEX-RECEIPT.md) |
| A percentile report repeats expensive sorting or omits a result ID | `python -S -B -m unittest test_discrete_quantile_receipt` | [Named batch quantile receipt](DISCRETE-QUANTILE-RECEIPT.md#review-a-whole-percentile-report-with-one-sort) |
| Discrete quantile returns wrong ordered rank | `python -S -B -m unittest test_discrete_quantile_receipt` | [Discrete quantile receipt](DISCRETE-QUANTILE-RECEIPT.md) |
| Same-day window median uses local instead of UTC ordering | `python -S -B -m unittest test_timetz_window_receipt` | [UTC window median receipt](TIMETZ-WINDOW-RECEIPT.md) |
| A later same-named column binds to old inputs | `python -S -B -m unittest test_rebound_column_receipt` | [Rebound column membership](REBOUND-COLUMN-RECEIPT.md) |
| Missing polar bars become zero or shift angle | `python -S -B -m unittest test_polar_bar_receipt` | [Polar bar identity](POLAR-BAR-RECEIPT.md) |
| Fixed-scale decimal rounding changes exact amounts | `python -S -B -m unittest test_decimal_round_receipt` | [Fixed-scale decimal receipt](DECIMAL-ROUND-RECEIPT.md) |
| Sorted insertion changes across chunk boundaries | `python -S -B -m unittest test_chunk_search_receipt` | [Chunk insertion receipt](CHUNK-SEARCH-RECEIPT.md) |
| Literal replacement changes unapproved text | `python -S -B try_literal_replace.py` | [Literal replacement receipt](LITERAL-REPLACE-RECEIPT.md) |
| Group totals match, but members differ | `python -S -B try_group_delivery.py` | [Membership receipt](REFERENCE.md#verify-the-members-not-just-the-sums) |
| Missing categories look like zero totals | `python -S -B try_categorical_roster.py` | [Category roster](CATEGORICAL-ROSTER-RECEIPT.md) |
| Integer IDs round in array comparisons | `python -S -B try_npy_membership.py` | [Actual NPY files](REFERENCE.md#verify-actual-npy-artifacts-without-numpy-or-json-conversion) |
| Mixed numeric comparisons depend on dtype | `python -S -B try_numpy_comparison_order.py` | [Comparison order](NUMPY-COMPARISON-ORDER.md) |
| Timestamp export loses sub-unit precision | `python -B try_parquet_timestamp_unit.py` (optional PyArrow) | [Direct Parquet receipt](TIMESTAMP-UNIT-RECEIPT.md#review-two-local-parquet-files-directly) |
| Arrow struct fields change in transit | `python -S -B try_arrow_struct_identity.py` | [Struct identity](ARROW-STRUCT-IDENTITY.md) |
| Arrow source buffers remain coupled to snapshots | `python -S -B try_arrow_snapshot_ownership.py` | [Snapshot ownership](ARROW-SNAPSHOT-OWNERSHIP.md) |
| Display and accessible name agree on a rounded number | `node diagnose-cli.mjs examples/rounded-integer.json` | [Formatter observations](REFERENCE.md#try-it-in-under-a-minute) |

## Workflow

1. Retain an independent approved source or contract; pin its digest if the selected receipt supports it.
2. Capture the actual result at the handoff boundary. Do not recreate the observed file from the approved source.
3. Run the appropriate receipt and inspect its report. Acceptance-oriented commands use 0 for the checked invariant, 1 for a discrepancy and 2 for unavailable or invalid evidence; formatter diagnostics use 0 for a successfully generated report, not necessarily agreement. Check the specific guide.

For example, the actual NPY trial compares 10,000 synthetic integer IDs against twenty lookup values. An intentionally rounded comparison selects 5,012 IDs; the exact contract selects twenty. The receipt detects the 4,992 extra selections and separately rejects an equal-count wrong-row control. This is a bounded demonstration, not a measurement of all NumPy workloads.

## More research and tools

- **JSONL schema sampling:** [late-column and row identity receipt](JSON-SCHEMA-ROSTER.md), 48 native calls on two DuckDB releases.

- **Multi-header CSV delivery:** [literal cell identity and short-row padding](HIERARCHICAL-CSV-RECEIPT.md), 360 native parses on two pandas versions.

- **JSON number handoff:** [exact nested scalar-array receipt](JSON-ENUM-RECEIPT.md), including tool-schema enum declarations.
- **Time and ordering:** [calendar steps](CALENDAR-STEP-RECEIPT.md), [business windows](BUSINESS-WINDOW-RECEIPT.md), [nanosecond windows](NS-WINDOW-RECEIPT.md), [offset admission](OFFSET-ADMISSION-RECEIPT.md), [local event instants](REFERENCE.md#equal-local-datetimes-can-identify-different-event-instants).
- **Tabular data:** [grouped boolean transitions](GROUPED-BOOLEAN-DIFF.md), [grouped mean](GROUPED-MEAN-RECEIPT.md), [exact interval membership](examples/DUCKDB-INTERVAL-MEMBERSHIP-RECEIPT.md), [semi-joins](examples/DUCKDB-SEMI-JOIN-RECEIPT.md), [nullable CSV](REFERENCE.md#nullable-csv-delivery-quoted-empty-is-not-null).
- **Arrow and Parquet:** [nested integer conversion](NESTED-INTEGER-RECEIPT.md), [temporal validity](ARROW-TEMPORAL-VALIDITY.md), [timestamp precision and rounding](TIMESTAMP-UNIT-RECEIPT.md), [Parquet sidecars](PARQUET-SIDECAR-RECEIPT.md), [nested predicate row identity](PARQUET-NESTED-FILTER-REPLAY.md), [logical index](PARQUET-INDEX-RECEIPT.md), [categorical domain/order](REFERENCE.md#parquet-category-order-is-not-decoded-row-identity).
- **Performance tradeoff:** [Boolean selection latency and memory](studies/mask-selection/README.md).
- **Horizontal shift:** [One-shot column shifting with native equivalence controls](COLUMN-SHIFT-PERFORMANCE.md).
- **Actual filtered-file acceptance:** [Raw mask delivery receipt](RAW-MASK-DELIVERY-RECEIPT.md).
- **Scientific arrays:** [sparse slices](SPARSE-SLICE-RECEIPT.md), [masked traces](MASKED-TRACE-RECEIPT.md), [FFT shape](FFT-SHAPE-RECEIPT.md), [spectrum grid](SPECTRUM-GRID-RECEIPT.md), [chart axes](AXIS-ALIGNMENT-RECEIPT.md).
- **Complete evidence:** [full technical reference](REFERENCE.md). This preserves all preceding research, native version observations, input schemas, commands and limitations.

## Verify locally

```sh
python -S -B -m unittest discover -v
node verify-offline.mjs
```

The offline gate refuses unexpected skips; native integration experiments have separate pinned dependencies and workflows. The included trials use synthetic data or previously captured synthetic native outputs, and do not establish performance or correctness outside the declared contract. Keep private source data and local reports private.

[MIT License](LICENSE)

### Grouped null-key left join
[Keyed-sum receipt](GROUPED-JOIN-RECEIPT.md): independently calculate
expected integer totals by stable left-row ID. Two actual pandas versions,
48 MultiIndex join cases rejected, 48 corresponding merge cases accepted. Run `python -S -B try_group_join.py` to verify actual captured results without pandas.

[Error-bar label ownership](BAR-ERROR-LABEL-RECEIPT.md): check actual annotation anchors independently of bar and error-artist ordering, with two native Matplotlib replays.

[Ordered vector cross products](ORDERED-CROSS-RECEIPT.md) · compare exact named components against an explicitly ordered basis, with two xarray replays.

- [Logit probability extent](LOGIT-EXTENT-RECEIPT.md): preserve finite tail samples and explicitly report zero/one endpoints; 56 native draw comparisons.

- [Ragged Float64 list receipt](RAGGED-FLOAT-RECEIPT.md): [15 kB extract-and-run kit](examples/ragged-float-demo-kit.zip) checks six pinned sample deliveries without installation. Optional direct Parquet mode audits exact list lengths and cell values.

- [Exact absolute tolerance](ABSOLUTE-TOLERANCE-RECEIPT.md): compare finite integers and binary64 values near 2^53 without rounding the difference; test actual decisions against a pinned roster.

- [Global numeric extrema receipt](EXTREME-COORDINATE-RECEIPT.md): preserve numeric value and coordinate position when labels repeat, including signed-infinity and missing-value boundaries.

- [Fixed-width binary row receipt](FIXED-BYTE-ROSTER.md): verify physical byte width and explicit row identity, independent of pandas object-only column discovery.

## Named-column projection

[Inclusive named-column slice receipt](COLUMN-SLICE-RECEIPT.md) audits exact CSV header order; 384 native Polars selections per version expose missing reverse-slice endpoints, while explicit ordered selection preserves values.

## Simultaneous column stages

[Snapshot-stage receipt](SNAPSHOT-STAGE-RECEIPT.md) compares actual delivered integer/null rows against independent simultaneous expressions; two native Polars versions show overwritten-input behavior.

[Task assignment certificate](ASSIGNMENT-CERTIFICATE.md) · maximize completed eligible tasks, then minimize exact cost; verify delivered assignments independently.

[Exact square assignment centering](SQUARE-ASSIGNMENT-EXACT.md) verifies native float-based solver candidates against exact original integer costs.

[Portable exact CSV assignment](SQUARE-ASSIGNMENT-CSV.md) · 10 KB no-install producer, certificate, and delivered CSV acceptance.

[SQLite external-content FTS5 receipt](SQLITE-FTS-MEMBERSHIP.md) verifies actual normalized term, row, column and position membership even when counts and integrity checks agree.

[Verified FTS5 rebuild copy](SQLITE-FTS-REBUILD-COPY.md) stages a new index rebuild and verifies literal source rows plus token positions before delivery.

[Portable FTS5 stale-index demo](SQLITE-FTS-PORTABLE.md) · 3.5 KB no-install audit/rebuild and real synthetic database, with native phrase-query readback.
