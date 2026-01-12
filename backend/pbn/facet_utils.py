from __future__ import annotations

from typing import Iterable, Optional

from .types import FacetResult, FacetRegion


def get_facet(fr: FacetResult, fid: int) -> Optional[FacetRegion]:
    if 0 <= fid < len(fr.facets):
        return fr.facets[fid]
    return None


def alive_facets(fr: FacetResult) -> Iterable[FacetRegion]:
    for f in fr.facets:
        if f is not None and f.pointCount > 0:
            yield f


def count_alive(fr: FacetResult) -> int:
    return sum(1 for _ in alive_facets(fr))


def alloc_facet_id(fr: FacetResult) -> int:
    for i, f in enumerate(fr.facets):
        if f is None:
            return i
    fr.facets.append(None)
    return len(fr.facets) - 1
