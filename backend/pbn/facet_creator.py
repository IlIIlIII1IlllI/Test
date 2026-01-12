from __future__ import annotations

from collections import deque
from typing import List, Tuple
import numpy as np

from .types import ColorMapResult, FacetRegion, FacetResult
from .settings import Settings


def build_facets(color_map: ColorMapResult, settings: Settings) -> FacetResult:
    idx_map = color_map.imgColorIndices
    h, w = idx_map.shape

    facet_map = np.full((h, w), -1, dtype=np.int32)
    facets: List[FacetRegion] = []

    q = deque()

    for y0 in range(h):
        for x0 in range(w):
            if facet_map[y0, x0] != -1:
                continue

            color_index = int(idx_map[y0, x0])
            fid = len(facets)

            facet_map[y0, x0] = fid
            q.clear()
            q.append((x0, y0))

            minx = maxx = x0
            miny = maxy = y0
            count = 0
            border_points: List[Tuple[int, int]] = []
            debug_pixels: List[int] | None = [] if settings.debugStoreFacetPixels else None

            while q:
                x, y = q.popleft()
                count += 1

                if x < minx: minx = x
                if x > maxx: maxx = x
                if y < miny: miny = y
                if y > maxy: maxy = y

                if debug_pixels is not None:
                    debug_pixels.append(y * w + x)

                # border test by color index differences
                is_border = False
                if x == 0 or int(idx_map[y, x - 1]) != color_index:
                    is_border = True
                if x == w - 1 or int(idx_map[y, x + 1]) != color_index:
                    is_border = True
                if y == 0 or int(idx_map[y - 1, x]) != color_index:
                    is_border = True
                if y == h - 1 or int(idx_map[y + 1, x]) != color_index:
                    is_border = True
                if is_border:
                    border_points.append((x, y))

                # expand component
                if x > 0 and facet_map[y, x - 1] == -1 and int(idx_map[y, x - 1]) == color_index:
                    facet_map[y, x - 1] = fid
                    q.append((x - 1, y))
                if x < w - 1 and facet_map[y, x + 1] == -1 and int(idx_map[y, x + 1]) == color_index:
                    facet_map[y, x + 1] = fid
                    q.append((x + 1, y))
                if y > 0 and facet_map[y - 1, x] == -1 and int(idx_map[y - 1, x]) == color_index:
                    facet_map[y - 1, x] = fid
                    q.append((x, y - 1))
                if y < h - 1 and facet_map[y + 1, x] == -1 and int(idx_map[y + 1, x]) == color_index:
                    facet_map[y + 1, x] = fid
                    q.append((x, y + 1))

            facet = FacetRegion(
                id=fid,
                colorIndex=color_index,
                pointCount=count,
                bbox=(minx, miny, maxx, maxy),
                border_points=border_points,
                neighbour_facets=None,
                neighbourFacetsIsDirty=True,
                debug_pixels=debug_pixels,
            )

            rgb = color_map.colorsByIndex[color_index]
            facet.colorRGB = (int(rgb[0]), int(rgb[1]), int(rgb[2]))
            facet.label = str(color_index + 1)
            facet.label_pos = ((minx + maxx) // 2, (miny + maxy) // 2)

            facets.append(facet)

    return FacetResult(facets=list(facets), facetMap=facet_map, width=w, height=h)
