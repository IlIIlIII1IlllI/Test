from __future__ import annotations

from typing import List, Dict, Optional, Tuple
import numpy as np

from .types import FacetResult, BorderSegment, PathPoint, OrientationEnum
from .facet_utils import alive_facets, get_facet
from .settings import Settings


def _neighbor_for_pathpoint(pp: PathPoint, fr: FacetResult) -> int:
    """Determine neighbour facet across the wall given by PathPoint orientation.
    Mirrors the concept used in TS segmenter that segments are 'adjacent to a neighbour'.
    """
    fm = fr.facetMap
    h, w = fm.shape
    x, y, o = pp.x, pp.y, pp.orientation

    # Determine a pixel coordinate on the outside side of the wall.
    # This matches our tracer convention (walls around the facet's outside).
    if o == OrientationEnum.Left:
        px, py = x - 1, y
    elif o == OrientationEnum.Right:
        px, py = x + 1, y
    elif o == OrientationEnum.Top:
        px, py = x, y - 1
    else:  # Bottom
        px, py = x, y + 1

    if px < 0 or py < 0 or px >= w or py >= h:
        return -1

    nid = int(fm[py, px])
    if nid < 0:
        return -1
    if get_facet(fr, nid) is None:
        return -1
    return nid


def _pp_to_segment_point(pp: PathPoint, scale: float = 1.0) -> Tuple[float, float]:
    """Convert PathPoint wall into a vertex coordinate. We use the wall's start vertex."""
    x, y, o = pp.x, pp.y, pp.orientation
    if o == OrientationEnum.Left:
        return (float(x) * scale, float(y) * scale)
    if o == OrientationEnum.Top:
        return (float(x) * scale, float(y) * scale)
    if o == OrientationEnum.Right:
        return (float(x + 1) * scale, float(y) * scale)
    return (float(x) * scale, float(y + 1) * scale)


def haar_halve_polyline(points: List[Tuple[float, float]], times: int) -> List[Tuple[float, float]]:
    pts = points
    for _ in range(max(0, int(times))):
        if len(pts) <= 2:
            break
        start = pts[0]
        end = pts[-1]
        interior = pts[1:-1]
        new_interior = []
        i = 0
        while i + 1 < len(interior):
            x1, y1 = interior[i]
            x2, y2 = interior[i + 1]
            new_interior.append(((x1 + x2) / 2.0, (y1 + y2) / 2.0))
            i += 2
        if i < len(interior):
            new_interior.append(interior[-1])
        pts = [start] + new_interior + [end]
    return pts


def build_segments_from_border_path(fr: FacetResult, settings: Settings) -> None:
    for facet in alive_facets(fr):
        facet.border_segments_loops = []
        if not facet.border_path or len(facet.border_path) < 2:
            continue

        # Chop segments when neighbour changes
        segs: List[BorderSegment] = []
        cur_nb = _neighbor_for_pathpoint(facet.border_path[0], fr)
        cur_points: List[Tuple[float, float]] = [_pp_to_segment_point(facet.border_path[0])]

        for pp in facet.border_path[1:]:
            nb = _neighbor_for_pathpoint(pp, fr)
            cur_points.append(_pp_to_segment_point(pp))
            if nb != cur_nb:
                segs.append(BorderSegment(neighborFacetId=cur_nb, points=cur_points))
                cur_nb = nb
                cur_points = [_pp_to_segment_point(pp)]

        if len(cur_points) >= 2:
            segs.append(BorderSegment(neighborFacetId=cur_nb, points=cur_points))

        # Haar reduction per segment
        for s in segs:
            s.points = haar_halve_polyline(s.points, settings.nrOfTimesToHalveBorderSegments)

        facet.border_segments_loops.append(segs)
