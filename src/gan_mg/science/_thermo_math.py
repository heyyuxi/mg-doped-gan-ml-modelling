"""Small shared stable math primitives for sampled thermodynamic paths."""
from __future__ import annotations

import math
from collections.abc import Iterable


def logsumexp(values: Iterable[float]) -> float:
    """Return log(sum(exp(values))) using a max shift and accurate summation."""
    xs = tuple(float(x) for x in values)
    if not xs or any(math.isnan(x) or x == math.inf for x in xs) or not any(math.isfinite(x) for x in xs):
        raise ValueError("logsumexp requires non-empty values without NaN or positive infinity")
    peak = max(xs)
    return peak + math.log(math.fsum(math.exp(x - peak) for x in xs))
