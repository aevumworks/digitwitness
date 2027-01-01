# Every fixed-width bit field needs an explicit width and sign policy

[NumPy #33915](https://github.com/numpy/numpy/issues/33915)
reports that zero with a zero/negative explicit width returns a
string rather than an insufficient-width error.

Actual NumPy 2.3.5 and 2.6.0 each evaluated 104 ordinary integer/width
pairs (13 signed and unsigned values including zero, eight declared
widths). The independent mixed convention, positive values unsigned
and negative values two's complement, agrees with each native result
in 101/104 cases. In both versions the three invalid zero-width cases
produce an empty or one-character string instead of rejection.
No protected input or third-party system was used.

The standalone fixed-width review requires a positive width and an
explicit unsigned, signed or NumPy mixed convention. It rejects
out-of-range values rather than wrapping overflow. It distinguishes
invalid width/value, wrong string length/alphabet, and same-length
wrong bits. For example, signed 128 cannot fit eight bits, while
unsigned 128 can.

```sh
python -S -B bit_width_receipt.py --value -128 --width 8 --mode signed
python -S -B bit_width_receipt.py --value 2 --width 4 --mode unsigned --observed 0011
```

The second command returns exit 1: the shape matches but the bits
are wrong. Width is bounded to 4096. This is a data representation
contract, not a binary file parser, endianness conversion, hardware
control or validation of a particular protocol.

[Native 2.3.5 captures](bit-width-235-observed.json) ·
[Native 2.6.0 captures](bit-width-260-observed.json).
Replay with exact NumPy release using `python bit_width_native.py`.
