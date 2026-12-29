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
