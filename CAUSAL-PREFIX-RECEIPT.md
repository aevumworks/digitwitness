# Check whether a causal output changes when only future tokens change

A black-box acceptance check for a **declared causal, per-token output**
contract. For a same-length pair of token sequences, locate their
longest identical initial prefix. In that region, the observed
output vectors should be equal within an explicitly approved absolute
tolerance. Changes in a future-only suffix are permitted. Require at
least one sufficiently changed suffix output as a positive sensitivity
control; otherwise the observation is inconclusive rather than
evidence of causal correctness.

Motivated by the reported AIMv2 causal-attention discrepancy
[Transformers #52518](https://github.com/huggingface/transformers/issues/52518).
This study does **not** reproduce that model or download any model
weights. It uses the documented [ONNX Attention operator](https://onnx.ai/onnx/operators/onnx__Attention.html)
on square synthetic Q/K/V arrays with no cache and no padding.
Zero queries/keys give uniform weights over permitted keys, allowing
every output cell to be checked with independent rational averaging.

Actual ONNX ReferenceEvaluator 1.23.2 and 1.24.0 each ran 27 paired
cases (sequence lengths 4/6/8, three prefix lengths, three controls).
Each generated model passed ONNX checker before evaluation.

| Contract control | Per version |
| --- | ---: |
| Causal, suffix-sensitive | 9 accepted |
| Unrestricted attention | 9 changed-prefix detections |
| Constant output | 9 inconclusive |

All synthetic output cells also matched the independent averages
within 0.0001. This is not a claim about production GPUs, cache/padding
alignment, stochastic models, causal hidden states in noncausal encoders,
or general proof of causal behavior beyond the selected perturbations.

## Try the real captured pair without installing anything

```sh
python -S -B try_causal_prefix.py
python -S -B -m unittest test_causal_prefix_receipt
```

The 4,737-byte demo capture has actual arrays produced for all three
controls and was byte-identical in both ONNX versions. It is independently
SHA-pinned. The original fixture remains unchanged.

## Check your own independently measured outputs

Prepare a plan with `atol`, a fixed `features` count and a list of
`cases`: each has a unique `id`, `base_tokens` and
`variant_tokens`. Every pair must have equal sequence lengths,
a nonempty common prefix and a changed suffix. The observation file
contains `cases` with those same IDs, a `base` and a `variant`;
each has its measured input `tokens` and actual `vectors` as a
two-dimensional [token, feature] array. Finite decimal JSON numbers
or strings are accepted; tolerance comparison uses exact rational
decimal values rather than silently converting to float. See the
[actual captured example](causal-prefix-demo.json) for the representation.
Pin the approved plan before capturing outputs from your model.
Do not reconstruct observed outputs from the reference or use these
fixtures as evidence of your own model.

```sh
python -S -B causal_prefix_receipt.py plan.json actual.json --plan-sha256 SHA256
```

Exit 0: all selected pairs have stable prefixes and sensitive suffixes.
Exit 1: prefix differences or missing/extra results (first changed row
and feature are reported). Exit 2: invalid/unavailable or inconclusive
evidence. Input files are read-only. Matching token IDs and dimensions
are necessary but cannot authenticate how output arrays were captured.
Use deterministic evaluation with identical approved model revision,
position conventions, mask and execution settings.

Native replay (optional, disposable Python environment):
```sh
python -m pip install onnx==1.24.0 numpy==2.6.0
python -B causal_prefix_native.py
python -B causal_prefix_native.py --demo
```

[ONNX 1.23.2](causal-prefix-123-observed.json) ·
[ONNX 1.24.0](causal-prefix-124-observed.json).
