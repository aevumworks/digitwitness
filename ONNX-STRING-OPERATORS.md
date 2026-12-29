# String tensor values can change even when an ONNX graph passes validation

[Where #9220](https://github.com/onnx/onnx/issues/9220),
[Pad #9221](https://github.com/onnx/onnx/issues/9221), and
[Scatter #9222](https://github.com/onnx/onnx/issues/9222) describe string
handling in the reference evaluator. This independent experiment builds
five synthetic opset-21 graphs (Where, ScatterElements, ScatterND,
Pad default and explicit empty-string Pad). Each passes actual
`onnx.checker.check_model(full_check=True)` before execution.

Actual ONNX 1.24.0 and NumPy 2.6.0, four source/update pairs (ASCII,
CJK/accented, supplementary Unicode, empty) × three host array
representations × five graphs = 60 executions. 24 match the declared
string values; 28 return different values, and 8 are rejected.

* Where and both scatter operators truncate long text in narrow
  fixed-width Unicode arrays. Scatter also truncates tested UTF-8
  byte arrays; bytes in Where are rejected rather than silently accepted.
  All twelve object-array cases across these three operators match.
* Default Pad gives `"0"` instead of `""` with tested fixed-width
  string arrays; all four object-array default cases are rejected.
  Explicit empty-string scalar Pad matches all 12 cases across the
  three array representations.

The expected shape and text are independently specified for each tiny
operator. The existing `string_tensor_receipt.review` compares exact
row-major string values and shape without coercing numbers to text.
Only valid UTF-8 byte scalars are decoded explicitly for the experiment;
this does not imply every runtime accepts every host representation, or
claim object arrays fix every ONNX operator. There is no trained model,
inference service, GPU, paid call, or real user data involved.

```sh
python -m pip install onnx==1.24.0 numpy==2.6.0
python -B onnx_string_operator_replay.py
python -S -B -m unittest test_string_tensor_receipt
```

See the generated native report `onnx-string-operator-observed.json`.
The existing no-dependency `string_tensor_receipt.py` CLI can also audit
an independently approved expected tensor against a captured output.

## Checker admission is not CPU deployment admission

`onnx_string_runtime_replay.py` runs a narrower cross-engine experiment
with Unicode and object-string host arrays only. It uses identical
serialized graph bytes (graph SHA-256 in the report), copied feeds,
independent literal expected outputs and explicit CPU provider with one
thread. ONNX Runtime telemetry is disabled before session creation.
Fixed-width byte-array input is outside this cross-engine comparison;
acceptance of a host dtype is not proof of semantic compatibility.

Actual ONNX Runtime 1.32.0 admits the Where and two scatter graphs.
All 24 executions on these graphs preserve the expected text. The two
Pad graphs pass ONNX full checking and are admitted by the reference
engine, but the CPU runtime has no matching Pad kernel for these graphs:
16 intended cases were therefore **not executed**. Among 40 reference
executions on identical inputs, 20 match, 16 differ, and four fail
output capture validation. Twelve actual reference results differ while
the corresponding CPU outputs match. This is not a claim that one
engine is uniformly more correct, or that a runtime can execute every
checker-valid graph.

All 60 captured comparable outputs were separately sent through the
existing no-dependency exact-string CLI with pinned literal expectations.
The rejected or kernel-unavailable cases are not counted as successful
receipts. The report exposes the synthetic outputs and graph digests,
not a device/profile benchmark.

```sh
python -m pip install onnx==1.24.0 numpy==2.6.0 onnxruntime==1.32.0
python -B onnx_string_runtime_replay.py
```
