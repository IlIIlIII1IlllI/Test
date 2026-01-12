from __future__ import annotations

from typing import List, Optional

from .typedarrays import BooleanArray2D
from .types import FacetResult, PathPoint, OrientationEnum
from .facet_utils import alive_facets


def buildFacetBorderPaths(facetResult: FacetResult) -> None:
    """Port of src/facetBorderTracer.ts buildFacetBorderPaths (sans async/delay).

    Key details:
    - borderMask BooleanArray2D is reused
    - facets processed largest first
    - xWall/yWall are BooleanArray2D(width+1,height+1)
    - start border point chosen on bbox edge
    - start orientation chosen L/T/R/B in this order
    """
    borderMask = BooleanArray2D(facetResult.width, facetResult.height)

    # sort by biggest facets first
    facets = list(alive_facets(facetResult))
    facetProcessingOrder = [f.id for f in sorted(facets, key=lambda f: f.pointCount, reverse=True)]

    for fid in facetProcessingOrder:
        f = facetResult.facets[fid]
        if f is None or not f.border_points:
            continue

        for (x, y) in f.border_points:
            borderMask.set(x, y, True)

        xWall = BooleanArray2D(facetResult.width + 1, facetResult.height + 1)
        yWall = BooleanArray2D(facetResult.width + 1, facetResult.height + 1)

        # find borderStartIndex on bbox edge
        minx, miny, maxx, maxy = f.bbox
        borderStartIndex = -1
        for i, (bx, by) in enumerate(f.border_points):
            if (bx == minx or bx == maxx) or (by == miny or by == maxy):
                borderStartIndex = i
                break
        if borderStartIndex < 0:
            borderStartIndex = 0

        sx, sy = f.border_points[borderStartIndex]
        pt = PathPoint(float(sx), float(sy), OrientationEnum.Left)

        # L T R B
        fm = facetResult.facetMap
        if pt.x - 1 < 0 or int(fm[int(pt.y), int(pt.x - 1)]) != f.id:
            pt.orientation = OrientationEnum.Left
        elif pt.y - 1 < 0 or int(fm[int(pt.y - 1), int(pt.x)]) != f.id:
            pt.orientation = OrientationEnum.Top
        elif pt.x + 1 >= facetResult.width or int(fm[int(pt.y), int(pt.x + 1)]) != f.id:
            pt.orientation = OrientationEnum.Right
        elif pt.y + 1 >= facetResult.height or int(fm[int(pt.y + 1), int(pt.x)]) != f.id:
            pt.orientation = OrientationEnum.Bottom

        f.border_path = getPath(pt, facetResult, f.id, borderMask, xWall, yWall)


def addPointToPath(path: List[PathPoint], pt: PathPoint, xWall: BooleanArray2D, fid: int, yWall: BooleanArray2D) -> None:
    path.append(pt)
    x = int(pt.x)
    y = int(pt.y)
    if pt.orientation == OrientationEnum.Left:
        xWall.set(x, y, True)
    elif pt.orientation == OrientationEnum.Top:
        yWall.set(x, y, True)
    elif pt.orientation == OrientationEnum.Right:
        xWall.set(x + 1, y, True)
    elif pt.orientation == OrientationEnum.Bottom:
        yWall.set(x, y + 1, True)


def getPath(pt: PathPoint, facetResult: FacetResult, fid: int, borderMask: BooleanArray2D, xWall: BooleanArray2D, yWall: BooleanArray2D) -> List[PathPoint]:
    finished = False
    path: List[PathPoint] = []
    addPointToPath(path, pt, xWall, fid, yWall)

    fm = facetResult.facetMap
    W = facetResult.width
    H = facetResult.height

    while not finished:
        possibleNextPoints: List[PathPoint] = []
        x = int(pt.x)
        y = int(pt.y)

        if pt.orientation == OrientationEnum.Left:
            # rotate to top
            if (((y - 1 >= 0 and int(fm[y - 1, x]) != fid) or (y - 1 < 0)) and (not yWall.get(x, y))):
                possibleNextPoints.append(PathPoint(float(x), float(y), OrientationEnum.Top))
            # rotate to bottom
            if (((y + 1 < H and int(fm[y + 1, x]) != fid) or (y + 1 >= H)) and (not yWall.get(x, y + 1))):
                possibleNextPoints.append(PathPoint(float(x), float(y), OrientationEnum.Bottom))
            # upwards
            if (y - 1 >= 0 and int(fm[y - 1, x]) == fid and ((x - 1 < 0) or int(fm[y - 1, x - 1]) != fid)
                    and borderMask.get(x, y - 1) and (not xWall.get(x, y - 1))):
                possibleNextPoints.append(PathPoint(float(x), float(y - 1), OrientationEnum.Left))
            # downwards
            if (y + 1 < H and int(fm[y + 1, x]) == fid and ((x - 1 < 0) or int(fm[y + 1, x - 1]) != fid)
                    and borderMask.get(x, y + 1) and (not xWall.get(x, y + 1))):
                possibleNextPoints.append(PathPoint(float(x), float(y + 1), OrientationEnum.Left))
            # left upwards diag
            if (y - 1 >= 0 and x - 1 >= 0 and int(fm[y - 1, x - 1]) == fid and borderMask.get(x - 1, y - 1)
                    and (not yWall.get(x - 1, y)) and (not yWall.get(x, y))):
                possibleNextPoints.append(PathPoint(float(x - 1), float(y - 1), OrientationEnum.Bottom))
            # left downwards diag
            if (y + 1 < H and x - 1 >= 0 and int(fm[y + 1, x - 1]) == fid and borderMask.get(x - 1, y + 1)
                    and (not yWall.get(x - 1, y + 1)) and (not yWall.get(x, y + 1))):
                possibleNextPoints.append(PathPoint(float(x - 1), float(y + 1), OrientationEnum.Top))

        elif pt.orientation == OrientationEnum.Top:
            # rotate to left
            if (((x - 1 >= 0 and int(fm[y, x - 1]) != fid) or (x - 1 < 0)) and (not xWall.get(x, y))):
                possibleNextPoints.append(PathPoint(float(x), float(y), OrientationEnum.Left))
            # rotate to right
            if (((x + 1 < W and int(fm[y, x + 1]) != fid) or (x + 1 >= W)) and (not xWall.get(x + 1, y))):
                possibleNextPoints.append(PathPoint(float(x), float(y), OrientationEnum.Right))
            # leftwards
            if (x - 1 >= 0 and int(fm[y, x - 1]) == fid and ((y - 1 < 0) or int(fm[y - 1, x - 1]) != fid)
                    and borderMask.get(x - 1, y) and (not yWall.get(x - 1, y))):
                possibleNextPoints.append(PathPoint(float(x - 1), float(y), OrientationEnum.Top))
            # rightwards
            if (x + 1 < W and int(fm[y, x + 1]) == fid and ((y - 1 < 0) or int(fm[y - 1, x + 1]) != fid)
                    and borderMask.get(x + 1, y) and (not yWall.get(x + 1, y))):
                possibleNextPoints.append(PathPoint(float(x + 1), float(y), OrientationEnum.Top))
            # left upwards diag
            if (y - 1 >= 0 and x - 1 >= 0 and int(fm[y - 1, x - 1]) == fid and borderMask.get(x - 1, y - 1)
                    and (not xWall.get(x, y - 1)) and (not xWall.get(x, y))):
                possibleNextPoints.append(PathPoint(float(x - 1), float(y - 1), OrientationEnum.Right))
            # right upwards diag
            if (y - 1 >= 0 and x + 1 < W and int(fm[y - 1, x + 1]) == fid and borderMask.get(x + 1, y - 1)
                    and (not xWall.get(x + 1, y - 1)) and (not xWall.get(x + 1, y))):
                possibleNextPoints.append(PathPoint(float(x + 1), float(y - 1), OrientationEnum.Left))

        elif pt.orientation == OrientationEnum.Right:
            # rotate to top
            if (((y - 1 >= 0 and int(fm[y - 1, x]) != fid) or (y - 1 < 0)) and (not yWall.get(x, y))):
                possibleNextPoints.append(PathPoint(float(x), float(y), OrientationEnum.Top))
            # rotate to bottom
            if (((y + 1 < H and int(fm[y + 1, x]) != fid) or (y + 1 >= H)) and (not yWall.get(x, y + 1))):
                possibleNextPoints.append(PathPoint(float(x), float(y), OrientationEnum.Bottom))
            # upwards
            if (y - 1 >= 0 and int(fm[y - 1, x]) == fid and ((x + 1 >= W) or int(fm[y - 1, x + 1]) != fid)
                    and borderMask.get(x, y - 1) and (not xWall.get(x + 1, y - 1))):
                possibleNextPoints.append(PathPoint(float(x), float(y - 1), OrientationEnum.Right))
            # downwards
            if (y + 1 < H and int(fm[y + 1, x]) == fid and ((x + 1 >= W) or int(fm[y + 1, x + 1]) != fid)
                    and borderMask.get(x, y + 1) and (not xWall.get(x + 1, y + 1))):
                possibleNextPoints.append(PathPoint(float(x), float(y + 1), OrientationEnum.Right))
            # right upwards diag
            if (y - 1 >= 0 and x + 1 < W and int(fm[y - 1, x + 1]) == fid and borderMask.get(x + 1, y - 1)
                    and (not yWall.get(x + 1, y)) and (not yWall.get(x, y))):
                possibleNextPoints.append(PathPoint(float(x + 1), float(y - 1), OrientationEnum.Bottom))
            # right downwards diag
            if (y + 1 < H and x + 1 < W and int(fm[y + 1, x + 1]) == fid and borderMask.get(x + 1, y + 1)
                    and (not yWall.get(x + 1, y + 1)) and (not yWall.get(x, y + 1))):
                possibleNextPoints.append(PathPoint(float(x + 1), float(y + 1), OrientationEnum.Top))

        elif pt.orientation == OrientationEnum.Bottom:
            # rotate to left
            if (((x - 1 >= 0 and int(fm[y, x - 1]) != fid) or (x - 1 < 0)) and (not xWall.get(x, y))):
                possibleNextPoints.append(PathPoint(float(x), float(y), OrientationEnum.Left))
            # rotate to right
            if (((x + 1 < W and int(fm[y, x + 1]) != fid) or (x + 1 >= W)) and (not xWall.get(x + 1, y))):
                possibleNextPoints.append(PathPoint(float(x), float(y), OrientationEnum.Right))
            # leftwards
            if (x - 1 >= 0 and int(fm[y, x - 1]) == fid and ((y + 1 >= H) or int(fm[y + 1, x - 1]) != fid)
                    and borderMask.get(x - 1, y) and (not yWall.get(x - 1, y + 1))):
                possibleNextPoints.append(PathPoint(float(x - 1), float(y), OrientationEnum.Bottom))
            # rightwards
            if (x + 1 < W and int(fm[y, x + 1]) == fid and ((y + 1 >= H) or int(fm[y + 1, x + 1]) != fid)
                    and borderMask.get(x + 1, y) and (not yWall.get(x + 1, y + 1))):
                possibleNextPoints.append(PathPoint(float(x + 1), float(y), OrientationEnum.Bottom))
            # left downwards diag
            if (y + 1 < H and x - 1 >= 0 and int(fm[y + 1, x - 1]) == fid and borderMask.get(x - 1, y + 1)
                    and (not xWall.get(x, y + 1)) and (not xWall.get(x, y))):
                possibleNextPoints.append(PathPoint(float(x - 1), float(y + 1), OrientationEnum.Right))
            # right downwards diag
            if (y + 1 < H and x + 1 < W and int(fm[y + 1, x + 1]) == fid and borderMask.get(x + 1, y + 1)
                    and (not xWall.get(x + 1, y + 1)) and (not xWall.get(x + 1, y))):
                possibleNextPoints.append(PathPoint(float(x + 1), float(y + 1), OrientationEnum.Left))

        if len(possibleNextPoints) >= 1:
            pt = possibleNextPoints[0]
            addPointToPath(path, pt, xWall, fid, yWall)
        else:
            finished = True

    # clear walls for reuse
    for p in path:
        xi = int(p.x)
        yi = int(p.y)
        if p.orientation == OrientationEnum.Left:
            xWall.set(xi, yi, False)
        elif p.orientation == OrientationEnum.Top:
            yWall.set(xi, yi, False)
        elif p.orientation == OrientationEnum.Right:
            xWall.set(xi + 1, yi, False)
        elif p.orientation == OrientationEnum.Bottom:
            yWall.set(xi, yi + 1, False)

    return path
