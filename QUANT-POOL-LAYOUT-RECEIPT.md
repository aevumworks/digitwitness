# Check the channel axis of quantized global pooling

[OpenCV #32132](https://github.com/opencv/opencv/issues/32132)
reports that a quantized pooling operator ignores channels_last.
The independent experiment uses generated small ONNX graphs and
actual local CPU-host inference, not a downloaded model.

OpenCV 5.1.0 with OpenCL disabled and ONNX Runtime 1.32.0
CPUExecutionProvider each evaluated 32 ordinary full-window
pooling graphs: four cubic spatial/channel shapes, two patterns,
two layouts and both QLinearGlobalAveragePool / full-window
QLinearAveragePool. The new OpenCV graph engine warned that
the requested target selection is not supported; we therefore
claim only this observed local runtime with OpenCL disabled,
not GPU backend behavior.

All 16 NCHW cases match an independent integer average oracle.
All 16 NHWC cases return a different shape in OpenCV.
ONNX Runtime matches the oracle in all 32 cases.
This intentionally narrow native fixture does not exercise
noncubic kernels or broader model compatibility.

```sh
python -S -B quant_pool_layout_receipt.py quant-pool-layout-example.json
python -S -B -m unittest test_quant_pool_layout_receipt
```

The receipt takes an explicit four-dimensional source shape,
flattened uint8 values, NCHW/NHWC layout, and observed shape
and flattened output values. It computes each full spatial
channel mean as a rational number, rounds ties to even, and
checks both shape and values. Equal input/output quantization
only (same scale and zero point), no padding or partial
pooling, at most 100,000 input elements. This is independent
of ONNX Runtime and OpenCV; it is not a general ONNX parser,
model-quality evaluation, or GPU performance benchmark.
The captured example exits 1.

Native replay uses opencv-python-headless 5.1.0.95, ONNX 1.24.0,
ONNX Runtime 1.32.0 and NumPy 2.3.5.
`python -B quant_pool_layout_native.py`.
[Native outcomes](quant-pool-layout-observed.json).
