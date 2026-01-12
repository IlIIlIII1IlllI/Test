from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional
import numpy as np

from .types import FacetResult
from .facet_utils import get_facet
from .facet_geometry_cache import ensure_neighbours_and_borderpoints

try:
    from scipy.spatial import cKDTree
    _HAS_SCIPY = True
except Exception:
    _HAS_SCIPY = False


@dataclass
class _NeighbourIndex:
    facet_id: int
    color_index: int
    border_points: np.ndarray
    kdtree: Optional[object] = None


def _build_neighbour_indices_cached(neighbour_ids: List[int], fr: FacetResult) -> List[_NeighbourIndex]:
    out: List[_NeighbourIndex] = []
    for nid in neighbour_ids:
        nb = get_facet(fr, nid)
        if nb is None or nb.pointCount <= 0:
            continue
        ensure_neighbours_and_borderpoints(nb, fr)
        pts_list = nb.border_points or []
        if not pts_list:
            continue
        pts = np.array(pts_list, dtype=np.float32)
        kd = cKDTree(pts) if _HAS_SCIPY else None
        out.append(_NeighbourIndex(facet_id=nid, color_index=nb.colorIndex, border_points=pts, kdtree=kd))
    return out


def _nearest_border_dist2(px: int, py: int, nb: _NeighbourIndex) -> float:
    if nb.kdtree is not None:
        d, _ = nb.kdtree.query([px, py], k=1)
        return float(d * d)
    dx = nb.border_points[:, 0] - px
    dy = nb.border_points[:, 1] - py
    return float(np.min(dx * dx + dy * dy))


def get_closest_neighbour_for_pixel(px: int, py: int, facet_color_index: int, neighbour_indices: List[_NeighbourIndex], color_distances: np.ndarray, eps: float = 1e-9) -> int:
    best_id = -1
    best_d2 = float('inf')
    best_cd = float('inf')

    for nb in neighbour_indices:
        d2 = _nearest_border_dist2(px, py, nb)
        if d2 + eps < best_d2:
            best_d2 = d2
            best_id = nb.facet_id
            best_cd = float(color_distances[facet_color_index, nb.color_index])
        elif abs(d2 - best_d2) <= eps:
            cd = float(color_distances[facet_color_index, nb.color_index])
            if cd < best_cd:
                best_cd = cd
                best_id = nb.facet_id

    return best_id


def delete_facet_voronoi(facet_id_to_remove: int, fr: FacetResult, img_color_indices: np.ndarray, color_distances: np.ndarray) -> List[int]:
    facet = get_facet(fr, facet_id_to_remove)
    if facet is None or facet.pointCount <= 0:
        return []

    ensure_neighbours_and_borderpoints(facet, fr)
    neighbour_ids = facet.neighbour_facets or []
    if not neighbour_ids:
        return []

    neighbour_indices = _build_neighbour_indices_cached(neighbour_ids, fr)
    if not neighbour_indices:
        return []

    fm = fr.facetMap
    h, w = fm.shape
    minx, miny, maxx, maxy = facet.bbox
    minx = max(0, minx); miny = max(0, miny)
    maxx = min(w - 1, maxx); maxy = min(h - 1, maxy)

    touched = set()

    for y in range(miny, maxy + 1):
        for x in range(minx, maxx + 1):
            if int(fm[y, x]) != facet.id:
                continue
            nid = get_closest_neighbour_for_pixel(x, y, facet.colorIndex, neighbour_indices, color_distances)
            if nid == -1:
                continue
            nb = get_facet(fr, nid)
            if nb is None:
                continue
            img_color_indices[y, x] = nb.colorIndex
            fm[y, x] = nb.id
            touched.add(nb.id)

    # original-like deletion: create hole in facets list
    fr.facets[facet_id_to_remove] = None
    return sorted(touched)
