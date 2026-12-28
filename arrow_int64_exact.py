"""Convert plain Arrow int64 arrays to pandas Int64 without floating intermediates."""
MAX_ROWS = 1_000_000


def exact_integer_array(array):
    import numpy as np
    import pandas as pd
    import pyarrow as pa
    if not isinstance(array, (pa.Array, pa.ChunkedArray)) or array.type != pa.int64():
        raise TypeError("a plain Arrow signed int64 Array or ChunkedArray is required")
    if len(array) > MAX_ROWS:
        raise ValueError("row budget exceeded")
    chunks = array.chunks if isinstance(array, pa.ChunkedArray) else [array]
    values = np.empty(len(array), dtype=np.int64)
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
        view = np.frombuffer(data, dtype="<i8", count=n, offset=offset * 8)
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
