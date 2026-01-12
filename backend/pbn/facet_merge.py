from __future__ import annotations

from typing import List, Set
import numpy as np

from .types import FacetResult
from .facet_utils import get_facet


def merge_facet_into(fr: FacetResult, src_id: int, dst_id: int) -> None:
    """Reassign all pixels of src facet to dst facet (bbox scan), then delete src facet (None)."""
    if src_id == dst_id:
        return
    src = get_facet(fr, src_id)
    dst = get_facet(fr, dst_id)
    if src is None or dst is None:
        return

    fm = fr.facetMap
    h, w = fm.shape

    minx, miny, maxx, maxy = src.bbox
    minx = max(0, minx); miny = max(0, miny)
    maxx = min(w-1, maxx); maxy = min(h-1, maxy)

    moved = 0
    for y in range(miny, maxy+1):
        for x in range(minx, maxx+1):
            if int(fm[y, x]) == src_id:
                fm[y, x] = dst_id
                moved += 1

    if moved > 0:
        # update dst metadata conservatively
        dminx, dminy, dmaxx, dmaxy = dst.bbox
        dst.bbox = (min(dminx, minx), min(dminy, miny), max(dmaxx, maxx), max(dmaxy, maxy))
        dst.pointCount += moved
        # invalidate caches
        dst.border_points = None
        dst.neighbour_facets = None
        dst.neighbourFacetsIsDirty = True

    # delete src
    fr.facets[src_id] = None


def merge_groups(fr: FacetResult, groups: List[Set[int]], rep_map: dict[int,int]) -> None:
    """Merge each group into its representative."""
    for g in groups:
        if not g:
            continue
        rep = rep_map[next(iter(g))]
        for fid in list(g):
            if fid != rep:
                merge_facet_into(fr, fid, rep)
