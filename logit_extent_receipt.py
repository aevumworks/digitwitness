"""Explicit finite logit extent, preserving all interior input probabilities."""
import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Extent:
    lower: float
    upper: float
    zeros: int
    ones: int
    interior: int


def logit_extent(values):
    """Finite binary64 probabilities; require two distinct interior values."""
    low = 1.0
    high = 0.0
    zeros = ones = interior = 0
    for value in values:
        if type(value) not in (int, float) or not 0 <= value <= 1 or not math.isfinite(value):
            raise ValueError('expected finite probability in [0, 1]')
        p = float(value)
        if p == 0:
            zeros += 1
        elif p == 1:
            ones += 1
        else:
            low = min(low, p)
            high = max(high, p)
            interior += 1
    if not 0 < low < high < 1:
        raise ValueError('need two distinct interior probabilities')
    # Extend to the closest representable endpoint neighbour only when
    # an endpoint is present. Do not clip, interpolate or rewrite samples.
    if ones:
        high = math.nextafter(1.0, 0.0)
    return Extent(low, high, zeros, ones, interior)
