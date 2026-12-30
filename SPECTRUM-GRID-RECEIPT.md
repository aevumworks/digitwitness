# Real-spectrum delivery: identical bins, different sample grids

A real FFT with length 4 or 5 can produce the same three complex bins:
an impulse at sample zero produces `[1+0j, 1+0j, 1+0j]` in either case.
The 8 kHz frequency grid differs: 0, 2000, 4000 Hz versus 0, 1600,
3200 Hz. Default `irfft` assumes an even transform length. This is
[documented NumPy behavior](https://numpy.org/doc/stable/reference/generated/numpy.fft.irfft.html),
not an upstream defect.

Native NumPy 2.3.5 and 2.6.0 each reproduced:

| Experiment | Result per version |
|---|---:|
| Even/next-odd impulse pairs with identical numeric bins | 32/32 |
| Identical little-endian complex128 payload bytes | 24/32 |
| Identical after canonicalizing signed zero | 32/32 |
| Default inverse/forward bins agree within 1e-14 | 32/32 |
| Default inverse returns wrong original length | 32/32 |
| Inverse with matched normalization reconstructs shifted impulse | 6/6 |
| Mismatched normalization fails amplitude control | 12/12 |

Canonicalization is diagnostic only. The reviewer never modifies bytes.
It checks a pinned, independently approved single-axis real-spectrum
manifest against captured metadata, exact little-endian complex128
payload identity, finite-value and byte-length conditions and the
observed inverse length. Input length and transform length are distinct;
frequency bins depend on transform length and sample rate. The reviewer
does not verify the transform computation, the accuracy of the supplied
metadata or the provenance of the capture. Missing or malformed metadata
is unavailable, not silently inferred. An absent inverse length does not
pass. The optional profile only supports axis 0, positive integer Hz and
input/transform lengths 2 through 1,000,000.

## No NumPy installation required for reviewing evidence

Both example captures use the same actual NumPy output bytes. Explicit
inverse length 5 passes; the default inverse length 4 does not.

```sh
PIN=49adf528ed4e7eeb14415c68f925b16fef914efe1c7b94c58128e7e958e61eb9
python -S -B spectrum_grid_review.py examples/spectrum-grid-plan.json examples/spectrum-grid-explicit.json examples/spectrum-grid-payload.bin --require-plan-sha256 "$PIN"
python -S -B spectrum_grid_review.py examples/spectrum-grid-plan.json examples/spectrum-grid-default.json examples/spectrum-grid-payload.bin --require-plan-sha256 "$PIN"
```

The second command exits 1, despite matching payload and metadata.
Exit 0 is match; 1 is difference; 2 is unavailable/invalid.
The prior FFT destination-buffer checker remains unchanged.

For native replay, install either tested NumPy version in an isolated
environment and run:

```sh
python -B spectrum_grid_replay.py
python -B spectrum_grid_native_receipt.py
python -B capture_spectrum_grid_review.py /tmp/fft-grid-fixtures
```

The native receipt matrix uses 32 odd lengths, two rates and three
normalizations per version: 192/192 explicit controls pass; all 576
incorrect default inverse, altered rate or altered normalization captures
fail. All inputs are synthetic diagnostic impulses, not user audio.
