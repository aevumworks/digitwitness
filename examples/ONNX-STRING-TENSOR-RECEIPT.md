# String tensor shape and type do not guarantee literal text

Three ONNX issue reports describe related reference-evaluator behavior:
[Where #9220](https://github.com/onnx/onnx/issues/9220),
[Scatter #9222](https://github.com/onnx/onnx/issues/9222), and
[Pad #9221](https://github.com/onnx/onnx/issues/9221).
We independently construct five small fictional string graphs, all
validated by the actual ONNX checker, with no weights or external data.
The same logical strings enter as narrow Unicode, object strings, or
wider Unicode. On ONNX 1.24.0 and ONNX Runtime 1.31.1 CPU, actual
results across 15 representation/operator cases per engine are:

* ONNX reference: 9 exact, 6 different. Where/ScatterElements/ScatterND
  truncate the selected longer string in the narrow representation.
  Pad with omitted value inserts numeric zero for object arrays or
  the string "0" for Unicode arrays, instead of empty strings.
  Explicit empty Pad value passes these reference fixtures.
* CPU execution provider: 9 exact results for Where and both Scatter
  operations, 6 Pad cases unavailable (implementation not supported).
  Unsupported is not a passing or incorrect tensor.

A receiver-independent standard-library review compares exact declared
shape, row-major text and actual scalar types, with no normalization or
string coercion. A numeric zero is not the empty string, a dropped
Unicode suffix is not the intended identifier, and an equal flat array
with different shape is not accepted.

```sh
python -S -B string_tensor_receipt.py expected.json observed.json --expected-sha256 APPROVED_SHA256
```

Inputs are JSON objects `{"shape":[2],"values":["0001","中文😀"]}`.
Expected data must be independently pinned. Exit 0 exact, 1 differs,
2 unavailable/invalid. The checker does not evaluate a graph, modify
files, print literal payloads, or claim general operator compatibility.
Unavailable runtime output must never be fabricated as a tensor.

Reproduce with `python -B -m examples.onnx_string_tensor_replay`
using pinned ONNX, ONNX Runtime and NumPy. The [native observations](onnx-string-tensor-observed.json)
record all 30 outcome statuses. This is an independent QA receipt,
not an upstream patch.

## Localize text identity loss at the input and initializer boundary

A second real ONNX Identity test uses nine fictional strings including
empty, leading/interior/trailing NUL, Chinese/emoji, decomposed/composed
Unicode and whitespace. The ten observed stages distinguish storage
from execution. Object-array feeds preserve every element in both
reference and CPU execution. With fixed-width NumPy Unicode, the
Python array projection already loses a trailing NUL; reference
execution preserves that altered projection, while CPU output differs
at three NUL-bearing elements. An inline TensorProto initializer has
all original UTF-8 bytes, but numpy_helper.to_array and reference
execution both lose a trailing NUL in this fixture; CPU runtime retains
all nine. These are exact observed boundaries, not a universal
Unicode-dtype or model-compatibility claim.

```python
from onnx_inline_string_tensor import object_feed, decode_inline_strings
feed = object_feed({"shape":[2],"values":["trail\x00","中文😀"]})
# For a trusted inline TensorProto only:
receipt_input = decode_inline_strings(tensor)
```

The optional bridge constructs object-string arrays from literal approved
values and checks the round trip, or decodes inline TensorProto
string_data as strict UTF-8 without converting through a fixed-width
array. It refuses external storage, other tensor types, malformed data,
and over-budget shapes. It cannot recover text already lost in a
preexisting array. Compare the real observed tensor with the original
approved values at every relevant stage.

[Native boundary observations](onnx-string-boundary-observed.json) and
`python -m examples.onnx_inline_string_checks` provide the exact replay.
