# Padded-batch outputs can differ even with the right token IDs

Separate from [causal prefix perturbation](CAUSAL-PREFIX-RECEIPT.md),
this receipt compares active **per-token outputs** in a padded batch
with independently measured unpadded single-example outputs, matched
by explicit row ID and active ordinal from the approved binary mask.
It applies only to a declared batch-invariance contract: use the same
model revision, position convention, deterministic evaluation settings
and compatible masks. Some models intentionally have different
semantics, so this is not a universal requirement.

For the native study, actual [ONNX Attention reference](https://onnx.ai/onnx/operators/onnx__Attention.html)
operations use square, noncausal, invented Q/K/V arrays with zero
queries and keys. Independently computed rational averages of the
allowed values verify every actual output cell. No model weights,
provider call, inference service or GPU is used.

Two ONNX versions (1.23.2 and 1.24.0, each NumPy 2.6.0) ran
36 cases each: widths 4/6/8, left/right/noncontiguous padding,
and four controls. Every case used a native batch evaluation
and two independent native single-example evaluations.

| Test control | Findings per version |
| --- | --- |
| Explicit approved mask applied | 9 accepted |
| Requested mask intentionally ignored | 9 different |
| Mask intentionally derived from token ID instead of position | 9 different |
| Correct batch results intentionally exchanged between rows | 9 different |

This is 72 paired batch cases / 216 actual native evaluations.
An active token has ID zero, just like the padding cells. Neither
equal token IDs nor equal output dimensions are sufficient.
The three failing conditions are intentionally constructed controls,
not ONNX runtime defects. All active outputs in the correct controls
matched their independent unpadded observations.

## Try the four actual captured controls, no installation

```sh
python -S -B try_padding_output.py
python -S -B -m unittest test_padding_output_receipt
```

The 9,947-byte demonstration capture is SHA-pinned, with byte-identical
actual output records from both native versions.

## Apply to your own output captures

An independently approved `plan.json` declares `atol`, `features`
and `rows`. Each row has a unique `id`, padded `tokens` and exact
binary integer `mask`. Rows have equal width, each with at least
one active position. The actual file has two arrays: `standalone`
rows contain the same ID, actual unpadded tokens and measured
`vectors`; `batch` rows contain the ID, actual padded tokens,
`requested_mask` and measured vectors. The mask is the request,
not a claim that a model implemented it internally. The exact
observation format is in the [native demo](padding-output-demo.json).
Do not synthesize your own measured arrays from the approved plan.

```sh
python -S -B padding_output_receipt.py plan.json actual.json --plan-sha256 SHA256
```

The checker compares active positions only, with exact rational
decimal absolute differences. All supplied vector cells must be
finite; padding vectors are not used for equality. Missing or extra
rows, changed input tokens/masks, or first differing active ordinal,
physical batch position and feature are reported. Duplicate IDs,
invalid shapes and wrong pins are unavailable. Exit 0 matches,
1 differs, 2 unavailable. A matching result checks only the selected
rows and outputs; it cannot authenticate the capture or prove
arbitrary model batch invariance.

Optional native reproduction (disposable Python environment):
```sh
python -m pip install onnx==1.24.0 numpy==2.6.0
python -B padding_output_native.py
python -B padding_output_native.py --demo
```

[ONNX 1.23.2](padding-output-123-observed.json) ·
[ONNX 1.24.0](padding-output-124-observed.json).
