"""One-shot horizontal shift for ordinary pandas frames, default missing fill."""
from copy import deepcopy
from numbers import Integral
import pandas as pd


def shift_columns(frame, periods):
    if type(frame) is not pd.DataFrame:
        raise TypeError("ordinary pandas DataFrame required")
    if isinstance(periods, bool) or not isinstance(periods, Integral):
        raise TypeError("one integer offset required")
    periods = int(periods)
    if (not periods or not frame.shape[1] or not len(frame)
            or not frame.flags.allows_duplicate_labels):
        return frame.shift(periods, axis=1)
    k = min(abs(periods), frame.shape[1])
    filler = frame.iloc[:, 0 if periods > 0 else -1].shift(len(frame))
    # A single filler construction retains the native boundary dtype.
    filler.attrs = {}
    fillers = pd.concat([filler] * k, axis=1, ignore_index=True)
    kept = frame.iloc[:, :-k] if periods > 0 else frame.iloc[:, k:]
    kept.attrs = {}
    pieces = [fillers, kept] if periods > 0 else [kept, fillers]
    out = pd.concat(pieces, axis=1, ignore_index=True)
    out.columns = frame.columns.copy()
    out.attrs = deepcopy(frame.attrs)
    out.flags.allows_duplicate_labels = frame.flags.allows_duplicate_labels
    return out
