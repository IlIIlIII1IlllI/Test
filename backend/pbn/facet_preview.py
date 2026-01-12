from __future__ import annotations

import numpy as np
from .types import FacetResult
from .facet_utils import alive_facets


def facet_preview_image(fr: FacetResult, seed: int = 1) -> np.ndarray:
    h, w = fr.facetMap.shape
    rng = np.random.default_rng(int(seed))

    colors = {f.id: rng.integers(0, 255, size=(3,), dtype=np.uint8) for f in alive_facets(fr)}

    out = np.zeros((h, w, 3), dtype=np.uint8)
    fm = fr.facetMap
    for y in range(h):
        for x in range(w):
            fid = int(fm[y, x])
            out[y, x] = colors.get(fid, (255, 255, 255))
    return out
