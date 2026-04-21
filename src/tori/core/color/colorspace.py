import numpy as np
from numba import njit, prange


@njit(parallel=True)
def rgb_to_csl(rgb):
    """Convert (N,3) float RGB array in [0,1] to CSL: chroma, saturation (HSL), lightness (HSL)."""
    csl = np.empty_like(rgb)
    n = rgb.shape[0]
    for i in prange(n):
        r = rgb[i, 0]
        g = rgb[i, 1]
        b = rgb[i, 2]
        cmax = max(r, g, b)
        cmin = min(r, g, b)
        delta = cmax - cmin
        L = 0.5 * (cmax + cmin)
        if delta == 0.0:
            S = 0.0
        else:
            denom = 1.0 - abs(2.0 * L - 1.0)
            S = delta / denom
        csl[i, 0] = delta
        csl[i, 1] = S
        csl[i, 2] = L
    return csl
