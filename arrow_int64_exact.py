"""Convert plain Arrow 64-bit integers without floating intermediates."""
MAX_ROWS = 1_000_000


def exact_integer_array(array):
    """Preserve the signed-only contract."""
    return _exact_integer_array(array, unsigned=False)


def exact_unsigned_integer_array(array):
    """Convert plain Arrow uint64 to pandas UInt64, preserving the validity mask."""
    return _exact_integer_array(array, unsigned=True)


def _exact_integer_array(array, *, unsigned):
    import numpy as np
    import pandas as pd
    import pyarrow as pa
    expected = pa.uint64() if unsigned else pa.int64()
    if not isinstance(array, (pa.Array, pa.ChunkedArray)) or array.type != expected:
        raise TypeError(f"a plain Arrow {expected} Array or ChunkedArray is required")
    if len(array) > MAX_ROWS:
        raise ValueError("row budget exceeded")
    chunks = array.chunks if isinstance(array, pa.ChunkedArray) else [array]
    values = np.empty(len(array), dtype=np.uint64 if unsigned else np.int64)
    missing = np.empty(len(array), dtype=np.bool_)
    pos = 0
    for chunk in chunks:
        n = len(chunk)
        if not n:
            continue
        valid, data = chunk.buffers()
        offset = chunk.offset
        # Arrow primitive int64 stores little-endian slots. The bitmap
        # uses least significant bit first; sliced arrays retain offsets.
        view = np.frombuffer(data, dtype="<u8" if unsigned else "<i8", count=n, offset=offset * 8)
        values[pos:pos+n] = view
        if valid is None:
            mask = np.zeros(n, dtype=np.bool_)
        else:
            byte, bit = divmod(offset, 8)
            count = (bit + n + 7)//8
            packed = np.frombuffer(valid, dtype=np.uint8, count=count, offset=byte)
            mask = np.unpackbits(packed, bitorder="little")[bit:bit+n] == 0
        if int(mask.sum()) != chunk.null_count:
            raise ValueError("validity bitmap disagrees with Arrow null count")
        missing[pos:pos+n] = mask
        pos += n
    if pos != len(array):
        raise ValueError("chunk length mismatch")
    # The contents of null slots are not meaningful. Initialize them
    # without accessing any floating-point representation.
    values[missing] = 0
    return pd.arrays.IntegerArray(values, missing, copy=False)
