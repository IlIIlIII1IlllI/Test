from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple
import math
import numpy as np

Point = Tuple[int, int]
FPoint = Tuple[float, float]
RGB = Tuple[int, int, int]


@dataclass
class ColorMapResult:
    imgColorIndices: np.ndarray  # (H,W) int32 palette index per pixel
    colorsByIndex: np.ndarray    # (K,3) uint8 RGB palette
    width: int
    height: int


class OrientationEnum:
    Left = 0
    Top = 1
    Right = 2
    Bottom = 3


@dataclass
class PathPoint:
    x: float
    y: float
    orientation: int

    def getWallX(self) -> float:
        x = float(self.x)
        if self.orientation == OrientationEnum.Left:
            x -= 0.5
        elif self.orientation == OrientationEnum.Right:
            x += 0.5
        return x

    def getWallY(self) -> float:
        y = float(self.y)
        if self.orientation == OrientationEnum.Top:
            y -= 0.5
        elif self.orientation == OrientationEnum.Bottom:
            y += 0.5
        return y

    def getNeighbour(self, facetResult: "FacetResult") -> int:
        # Match src/facetmanagement.ts PathPoint.getNeighbour
        xi = int(self.x)
        yi = int(self.y)
        fm = facetResult.facetMap
        h, w = fm.shape
        if self.orientation == OrientationEnum.Left:
            if xi - 1 >= 0:
                return int(fm[yi, xi - 1])
        elif self.orientation == OrientationEnum.Right:
            if xi + 1 < w:
                return int(fm[yi, xi + 1])
        elif self.orientation == OrientationEnum.Top:
            if yi - 1 >= 0:
                return int(fm[yi - 1, xi])
        elif self.orientation == OrientationEnum.Bottom:
            if yi + 1 < h:
                return int(fm[yi + 1, xi])
        return -1

    def distanceTo(self, other: "PathPoint") -> float:
        return math.hypot(float(self.x) - float(other.x), float(self.y) - float(other.y))

    def __str__(self) -> str:
        return f"{self.x},{self.y} {self.orientation}"


@dataclass
class BorderSegment:
    neighborFacetId: int
    points: List[FPoint]


@dataclass
class FacetBoundarySegment:
    # originalSegment is a PathSegment (see segmenter)
    originalSegment: object
    neighbour: int
    reverseOrder: bool


@dataclass
class FacetRegion:
    id: int
    colorIndex: int
    pointCount: int
    bbox: Tuple[int, int, int, int]  # inclusive

    # display helpers
    colorRGB: Optional[RGB] = None
    label: str = ""
    label_pos: Point = (0, 0)

    # caches
    border_points: Optional[List[Point]] = None
    neighbour_facets: Optional[List[int]] = None
    neighbourFacetsIsDirty: bool = True

    debug_pixels: Optional[List[int]] = None

    # border processing
    border_path: Optional[List[PathPoint]] = None
    borderSegments: Optional[List[Optional[FacetBoundarySegment]]] = None


@dataclass
class FacetResult:
    facets: List[Optional[FacetRegion]]
    facetMap: np.ndarray  # (H,W)
    width: int
    height: int
