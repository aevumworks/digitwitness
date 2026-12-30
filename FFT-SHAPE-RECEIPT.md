# FFT can return success without honoring an output-buffer contract

[NumPy #33824](https://github.com/numpy/numpy/issues/33824)
reports broadcasting into a wrong-shaped `out` buffer. The independent
fixture covers all 14 FFT functions accepting out, three transformed
axis choices, default or positive explicit lengths and two normalization
modes on small invented arrays. One untransformed dimension is 1.
The approved shape is derived without invoking NumPy, and independently
compared to the actual no-out computation.

Actual NumPy 2.3.5 and 2.6.0, 168 transforms per version:

| Observation | 2.3.5 | 2.6.0 |
|---|---:|---:|
| Wrong broadcastable out accepted | 168 | 168 |
| Wrong out buffer modified | 132 | 168 |
| Wrong out returned as the supplied array | 132 | 168 |
| Correct shape but supplied output does not match no-out result | 36 | 0 |
| Correct-shape returned value matches no-out result | 168 | 168 |
| Independent shape oracle agrees | 168 | 168 |
| Exact no-out result explicitly copied to approved buffer | 168 | 168 |

The 36 older correct-shape cases return a different array with the
right values while the supplied buffer does not contain those values.
Therefore a caller relying on mutation should validate the actual
destination, not only the returned result. The observation is scoped
to the tested releases and synthetic arrays, not a claim about every
FFT implementation or numerical accuracy.

`require_shape` rejects broadcastable expansion, incorrect rank and
incorrect transformed length before a call. `copy_verified` is an
opt-in fallback for an already computed no-out result: exact shape and
dtype, writable plain ndarray, no broadcasting or casting. It does
allocate the independent result, so it is not a replacement for
allocation-free FFT. It cannot validate numerical correctness of the
producer itself.

```sh
python -S -B -m unittest test_fft_shape_receipt
python -B fft_shape_replay.py
```

Profile: positive input dimensions, explicit unique axes, no sentinel
lengths, only 14 named transforms, default or positive explicit
transform sizes. No model inference, production output or user data.
