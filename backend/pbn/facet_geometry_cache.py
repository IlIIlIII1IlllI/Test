from __future__ import annotations

from typing import List
import numpy as np

from .types import FacetResult, FacetRegion, Point


def _recompute_border_points_bbox_scan(f: FacetRegion, fm: np.ndarray) -> List[Point]:
    h, w = fm.shape
    minx, miny, maxx, maxy = f.bbox
    minx = max(0, minx); miny = max(0, miny)
    maxx = min(w - 1, maxx); maxy = min(h - 1, maxy)

    border: List[Point] = []
    for y in range(miny, maxy + 1):
        for x in range(minx, maxx + 1):
            if int(fm[y, x]) != f.id:
                continue
            is_border = False
            if x == 0 or int(fm[y, x - 1]) != f.id:
                is_border = True
            if x == w - 1 or int(fm[y, x + 1]) != f.id:
                is_border = True
            if y == 0 or int(fm[y - 1, x]) != f.id:
                is_border = True
            if y == h - 1 or int(fm[y + 1, x]) != f.id:
                is_border = True
            if is_border:
                border.append((x, y))
    return border


def ensure_neighbours_and_borderpoints(f: FacetRegion | None, fr: FacetResult) -> None:
    if f is None:
        return
    if f.pointCount <= 0:
        f.border_points = []
        f.neighbour_facets = []
        f.neighbourFacetsIsDirty = False
        return

    if not f.neighbourFacetsIsDirty and f.border_points is not None and f.neighbour_facets is not None:
        return

    fm = fr.facetMap

    if f.border_points is None or f.neighbourFacetsIsDirty:
        f.border_points = _recompute_border_points_bbox_scan(f, fm)

    h, w = fm.shape
    neigh = set()
    for x, y in f.border_points:
        if x > 0:
            nid = int(fm[y, x - 1])
            if nid != f.id and nid >= 0:
                neigh.add(nid)
        if x < w - 1:
            nid = int(fm[y, x + 1])
            if nid != f.id and nid >= 0:
                neigh.add(nid)
        if y > 0:
            nid = int(fm[y - 1, x])
            if nid != f.id and nid >= 0:
                neigh.add(nid)
        if y < h - 1:
            nid = int(fm[y + 1, x])
            if nid != f.id and nid >= 0:
                neigh.add(nid)

    f.neighbour_facets = sorted(neigh)
    f.neighbourFacetsIsDirty = False


def mark_dirty(fr: FacetResult, facet_ids: set[int], include_one_hop_neighbours: bool = True) -> None:
    # mark direct
    for fid in facet_ids:
        if 0 <= fid < len(fr.facets) and fr.facets[fid] is not None:
            fr.facets[fid].neighbourFacetsIsDirty = True

    if not include_one_hop_neighbours:
        return

    expanded = set(facet_ids)
    for fid in list(facet_ids):
        if 0 <= fid < len(fr.facets):
            f = fr.facets[fid]
            if f is not None and f.neighbour_facets:
                expanded.update(f.neighbour_facets)

    for fid in expanded:
        if 0 <= fid < len(fr.facets) and fr.facets[fid] is not None:
            fr.facets[fid].neighbourFacetsIsDirty = True
