from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional

from .types import FacetResult, PathPoint, OrientationEnum, FacetBoundarySegment


@dataclass
class PathSegment:
    points: List[PathPoint]
    neighbour: int


def buildFacetBorderSegments(facetResult: FacetResult, nrOfTimesToHalvePoints: int = 2) -> None:
    segmentsPerFacet = prepareSegmentsPerFacet(facetResult)
    reduceSegmentComplexity(facetResult, segmentsPerFacet, nrOfTimesToHalvePoints)
    matchSegmentsWithNeighbours(facetResult, segmentsPerFacet)


def prepareSegmentsPerFacet(facetResult: FacetResult) -> List[Optional[List[Optional[PathSegment]]]]:
    segmentsPerFacet: List[Optional[List[Optional[PathSegment]]]] = [None] * len(facetResult.facets)

    for f in facetResult.facets:
        if f is None or not f.border_path or len(f.border_path) <= 1:
            continue

        segments: List[PathSegment] = []
        currentPoints: List[PathPoint] = [f.border_path[0]]

        for i in range(1, len(f.border_path)):
            prevBorderPoint = f.border_path[i - 1]
            curBorderPoint = f.border_path[i]

            oldNeighbour = prevBorderPoint.getNeighbour(facetResult)
            curNeighbour = curBorderPoint.getNeighbour(facetResult)

            isTransitionPoint = False

            if oldNeighbour != curNeighbour:
                isTransitionPoint = True
            else:
                if oldNeighbour != -1:
                    # tight rotation diagonal neighbour check
                    if prevBorderPoint.x == curBorderPoint.x and prevBorderPoint.y == curBorderPoint.y:
                        # rotation turn
                        if ((prevBorderPoint.orientation == OrientationEnum.Top and curBorderPoint.orientation == OrientationEnum.Left) or
                            (prevBorderPoint.orientation == OrientationEnum.Left and curBorderPoint.orientation == OrientationEnum.Top)):
                            diagNeighbour = int(facetResult.facetMap[int(curBorderPoint.y - 1), int(curBorderPoint.x - 1)])
                            if diagNeighbour != oldNeighbour:
                                isTransitionPoint = True
                        elif ((prevBorderPoint.orientation == OrientationEnum.Top and curBorderPoint.orientation == OrientationEnum.Right) or
                              (prevBorderPoint.orientation == OrientationEnum.Right and curBorderPoint.orientation == OrientationEnum.Top)):
                            diagNeighbour = int(facetResult.facetMap[int(curBorderPoint.y - 1), int(curBorderPoint.x + 1)])
                            if diagNeighbour != oldNeighbour:
                                isTransitionPoint = True
                        elif ((prevBorderPoint.orientation == OrientationEnum.Bottom and curBorderPoint.orientation == OrientationEnum.Left) or
                              (prevBorderPoint.orientation == OrientationEnum.Left and curBorderPoint.orientation == OrientationEnum.Bottom)):
                            diagNeighbour = int(facetResult.facetMap[int(curBorderPoint.y + 1), int(curBorderPoint.x - 1)])
                            if diagNeighbour != oldNeighbour:
                                isTransitionPoint = True
                        elif ((prevBorderPoint.orientation == OrientationEnum.Bottom and curBorderPoint.orientation == OrientationEnum.Right) or
                              (prevBorderPoint.orientation == OrientationEnum.Right and curBorderPoint.orientation == OrientationEnum.Bottom)):
                            diagNeighbour = int(facetResult.facetMap[int(curBorderPoint.y + 1), int(curBorderPoint.x + 1)])
                            if diagNeighbour != oldNeighbour:
                                isTransitionPoint = True

            currentPoints.append(curBorderPoint)

            if isTransitionPoint:
                if len(currentPoints) > 1:
                    segments.append(PathSegment(points=currentPoints, neighbour=oldNeighbour))
                    currentPoints = [curBorderPoint]

        # remainder merge to first if same neighbour
        if len(currentPoints) > 1:
            oldNeighbour = f.border_path[-1].getNeighbour(facetResult)
            if len(segments) > 0 and segments[0].neighbour == oldNeighbour:
                segments[0].points = currentPoints + segments[0].points
            else:
                segments.append(PathSegment(points=currentPoints, neighbour=oldNeighbour))

        segmentsPerFacet[f.id] = [s for s in segments]

    return segmentsPerFacet


def reduceSegmentComplexity(facetResult: FacetResult, segmentsPerFacet: List[Optional[List[Optional[PathSegment]]]], nrOfTimesToHalvePoints: int) -> None:
    for f in facetResult.facets:
        if f is None:
            continue
        segs = segmentsPerFacet[f.id]
        if not segs:
            continue
        for segment in segs:
            if segment is None:
                continue
            for _ in range(int(nrOfTimesToHalvePoints)):
                segment.points = reduceSegmentHaarWavelet(segment.points, True, facetResult.width, facetResult.height)


def isOutsideBorderPoint(point: PathPoint, width: int, height: int) -> bool:
    return point.x == 0 or point.y == 0 or point.x == width - 1 or point.y == height - 1


def reduceSegmentHaarWavelet(newpath: List[PathPoint], skipOutsideBorders: bool, width: int, height: int) -> List[PathPoint]:
    if len(newpath) <= 5:
        return newpath
    reducedPath: List[PathPoint] = []
    reducedPath.append(newpath[0])

    i = 1
    while i < len(newpath) - 2:
        if (not skipOutsideBorders) or (skipOutsideBorders and (not isOutsideBorderPoint(newpath[i], width, height))):
            cx = (newpath[i].x + newpath[i + 1].x) / 2.0
            cy = (newpath[i].y + newpath[i + 1].y) / 2.0
            reducedPath.append(PathPoint(cx, cy, OrientationEnum.Left))
        else:
            reducedPath.append(newpath[i])
            reducedPath.append(newpath[i + 1])
        i += 2

    reducedPath.append(newpath[-1])
    return reducedPath


def matchSegmentsWithNeighbours(facetResult: FacetResult, segmentsPerFacet: List[Optional[List[Optional[PathSegment]]]]) -> None:
    MAX_DISTANCE = 4

    # reserve borderSegments on facets
    for f in facetResult.facets:
        if f is not None and segmentsPerFacet[f.id] is not None:
            f.borderSegments = [None] * len(segmentsPerFacet[f.id])

    count = 0

    for f in facetResult.facets:
        if f is None:
            continue
        segs = segmentsPerFacet[f.id]
        if segs is None or f.borderSegments is None:
            continue

        for s in range(len(segs)):
            segment = segs[s]
            if segment is not None and f.borderSegments[s] is None:
                f.borderSegments[s] = FacetBoundarySegment(segment, segment.neighbour, False)

                if segment.neighbour != -1:
                    neighbourFacet = facetResult.facets[segment.neighbour] if segment.neighbour < len(facetResult.facets) else None
                    matchFound = False

                    if neighbourFacet is not None:
                        neighbourSegments = segmentsPerFacet[segment.neighbour]
                        if neighbourSegments is not None:
                            for ns in range(len(neighbourSegments)):
                                neighbourSegment = neighbourSegments[ns]
                                if neighbourSegment is not None and neighbourSegment.neighbour == f.id:
                                    segStartPoint = segment.points[0]
                                    segEndPoint = segment.points[-1]
                                    nSegStartPoint = neighbourSegment.points[0]
                                    nSegEndPoint = neighbourSegment.points[-1]

                                    matchesStraight = (segStartPoint.distanceTo(nSegStartPoint) <= MAX_DISTANCE and
                                                      segEndPoint.distanceTo(nSegEndPoint) <= MAX_DISTANCE)
                                    matchesReverse = (segStartPoint.distanceTo(nSegEndPoint) <= MAX_DISTANCE and
                                                     segEndPoint.distanceTo(nSegStartPoint) <= MAX_DISTANCE)

                                    if matchesStraight and matchesReverse:
                                        # hourglass resolve: choose closer
                                        if (segStartPoint.distanceTo(nSegStartPoint) + segEndPoint.distanceTo(nSegEndPoint) <
                                            segStartPoint.distanceTo(nSegEndPoint) + segEndPoint.distanceTo(nSegStartPoint)):
                                            matchesStraight = True
                                            matchesReverse = False
                                        else:
                                            matchesStraight = False
                                            matchesReverse = True

                                    if matchesStraight:
                                        if neighbourFacet.borderSegments is None:
                                            neighbourFacet.borderSegments = [None] * len(neighbourSegments)
                                        neighbourFacet.borderSegments[ns] = FacetBoundarySegment(segment, f.id, False)
                                        neighbourSegments[ns] = None
                                        matchFound = True
                                        break
                                    elif matchesReverse:
                                        if neighbourFacet.borderSegments is None:
                                            neighbourFacet.borderSegments = [None] * len(neighbourSegments)
                                        neighbourFacet.borderSegments[ns] = FacetBoundarySegment(segment, f.id, True)
                                        neighbourSegments[ns] = None
                                        matchFound = True
                                        break

                    # no match found: keep segment as-is

                # clear current segment so it can't be processed again
                segs[s] = None

            count += 1
