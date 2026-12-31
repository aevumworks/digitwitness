"""Validate numeric stem input before Matplotlib adds artists to an Axes."""
import math


def draw_numeric_stem(ax, locations, heads, *, orientation="vertical", bottom=0, label=None):
    """Return a native StemContainer, or None for an explicitly absent series.

    This bounded adapter skips matched empty vectors; no placeholder points.
    Malformed, masked or nonfinite inputs fail before calling Matplotlib.
    It does not promise rollback of arbitrary native rendering failures.
    """
    import numpy as np
    if orientation not in ("vertical", "horizontal"):
        raise ValueError("unsupported orientation")
    try:
        valid = type(bottom) in (int, float) and math.isfinite(bottom)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError("finite numeric bottom required")
    if label is not None and not isinstance(label, str):
        raise ValueError("label must be a string or None")
    vectors = []
    for value in (locations, heads):
        if np.ma.isMaskedArray(value):
            raise ValueError("masked data require an explicit missing-data policy")
        v = np.asarray(value)
        if v.ndim != 1 or v.dtype.kind not in "iuf" or not np.isfinite(v).all():
            raise ValueError("one-dimensional finite numeric data required")
        vectors.append(v)
    x, y = vectors
    if len(x) != len(y):
        raise ValueError("location and head lengths differ")
    if not len(x):
        return None
    return ax.stem(x, y, orientation=orientation, bottom=bottom, label=label)
