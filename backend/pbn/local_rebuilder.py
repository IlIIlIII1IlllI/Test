from __future__ import annotations

from dataclasses import dataclass
from collections import deque
from typing import Optional, Set, Tuple
import numpy as np

from .types import FacetResult, FacetRegion
from .facet_utils import get_facet, alloc_facet_id
from .unionfind import UnionFind


@dataclass
class RebuildStats:
    roi: Tuple[int, int, int, int]
    new_facets: int
    merged_existing_facets: int


def _clamp_roi(roi, w, h):
    x0, y0, x1, y1 = roi
    return (max(0, x0), max(0, y0), min(w - 1, x1), min(h - 1, y1))


def _union_bboxes(fr: FacetResult, ids: Set[int]) -> Optional[Tuple[int, int, int, int]]:
    boxes = []
    for fid in ids:
        f = get_facet(fr, fid)
        if f is not None:
            boxes.append(f.bbox)
    if not boxes:
        return None
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


def local_rebuild_after_deletion(fr: FacetResult, img_color_indices: np.ndarray, rebuild_ids: Set[int], margin: int = 2, debug_store_pixels: bool = False) -> RebuildStats:
    fm = fr.facetMap
    h, w = fm.shape

    roi0 = _union_bboxes(fr, rebuild_ids)
    if roi0 is None:
        return RebuildStats(roi=(0, 0, -1, -1), new_facets=0, merged_existing_facets=0)

    x0, y0, x1, y1 = roi0
    roi = _clamp_roi((x0 - margin, y0 - margin, x1 + margin, y1 + margin), w, h)
    x0, y0, x1, y1 = roi

    unassigned = np.zeros((y1 - y0 + 1, x1 - x0 + 1), dtype=np.bool_)

    # unassign pixels of rebuild facets
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            fid = int(fm[y, x])
            if fid in rebuild_ids:
                fm[y, x] = -1
                unassigned[y - y0, x - x0] = True

    uf = UnionFind()
    q = deque()

    # seed from adjacent stable facets of same color
    for ry in range(unassigned.shape[0]):
        for rx in range(unassigned.shape[1]):
            if not unassigned[ry, rx]:
                continue
            x = x0 + rx
            y = y0 + ry
            c = int(img_color_indices[y, x])
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if nx < 0 or ny < 0 or nx >= w or ny >= h:
                    continue
                fid2 = int(fm[ny, nx])
                if fid2 >= 0 and fid2 not in rebuild_ids and get_facet(fr, fid2) is not None and int(img_color_indices[ny, nx]) == c:
                    uf.add(fid2)
                    q.append((x, y, fid2, c))

    while q:
        x, y, seed_id, c = q.popleft()
        ry, rx = y - y0, x - x0
        if ry < 0 or ry >= unassigned.shape[0] or rx < 0 or rx >= unassigned.shape[1]:
            continue
        if not unassigned[ry, rx] or int(img_color_indices[y, x]) != c:
            continue

        # merge stable ids if they meet
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if nx < 0 or ny < 0 or nx >= w or ny >= h:
                continue
            fid2 = int(fm[ny, nx])
            if fid2 >= 0 and fid2 not in rebuild_ids and get_facet(fr, fid2) is not None and int(img_color_indices[ny, nx]) == c:
                uf.union(seed_id, fid2)

        rep = uf.find(seed_id)
        fm[y, x] = rep
        unassigned[ry, rx] = False

        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if nx < x0 or nx > x1 or ny < y0 or ny > y1:
                continue
            if unassigned[ny - y0, nx - x0] and int(img_color_indices[ny, nx]) == c:
                q.append((nx, ny, rep, c))

    if uf.parent:
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                fid = int(fm[y, x])
                if fid in uf.parent:
                    fm[y, x] = uf.find(fid)

    merged_existing = len(set(uf.find(i) for i in uf.parent.keys())) if uf.parent else 0

    visited = np.zeros_like(unassigned, dtype=np.bool_)
    q2 = deque()
    new_facets = 0

    for ry in range(unassigned.shape[0]):
        for rx in range(unassigned.shape[1]):
            if not unassigned[ry, rx] or visited[ry, rx]:
                continue
            x = x0 + rx
            y = y0 + ry
            c = int(img_color_indices[y, x])

            new_id = alloc_facet_id(fr)
            dbg = [] if debug_store_pixels else None

            fr.facets[new_id] = FacetRegion(
                id=new_id,
                colorIndex=c,
                pointCount=0,
                bbox=(10**9, 10**9, -1, -1),
                border_points=None,
                neighbour_facets=None,
                neighbourFacetsIsDirty=True,
                debug_pixels=dbg,
            )

            visited[ry, rx] = True
            unassigned[ry, rx] = False
            fm[y, x] = new_id
            q2.clear()
            q2.append((x, y))

            minx = maxx = x
            miny = maxy = y
            count = 0

            while q2:
                cx, cy = q2.popleft()
                count += 1
                if dbg is not None:
                    dbg.append(cy * w + cx)
                if cx < minx: minx = cx
                if cx > maxx: maxx = cx
                if cy < miny: miny = cy
                if cy > maxy: maxy = cy

                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if nx < x0 or nx > x1 or ny < y0 or ny > y1:
                        continue
                    rrx, rry = nx - x0, ny - y0
                    if visited[rry, rrx] or not unassigned[rry, rrx]:
                        continue
                    if int(img_color_indices[ny, nx]) != c:
                        continue
                    visited[rry, rrx] = True
                    unassigned[rry, rrx] = False
                    fm[ny, nx] = new_id
                    q2.append((nx, ny))

            f = fr.facets[new_id]
            f.pointCount = count
            f.bbox = (minx, miny, maxx, maxy)
            f.label = str(c + 1)
            f.label_pos = ((minx + maxx) // 2, (miny + maxy) // 2)

            new_facets += 1

    return RebuildStats(roi=roi, new_facets=new_facets, merged_existing_facets=merged_existing)
