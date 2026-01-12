from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Tuple

RGB = Tuple[int, int, int]


@dataclass
class OutputProfile:
    name: str = "full"
    svgShowLabels: bool = True
    svgFillFacets: bool = True
    svgShowBorders: bool = True
    svgSizeMultiplier: int = 3
    svgFontSize: int = 50
    svgFontColor: str = "#333"
    svgBorderStrokeWidth: float = 1.0  # base stroke width in image pixels, multiplied by svgSizeMultiplier

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "OutputProfile":
        return OutputProfile(
            name=d.get("name", "full"),
            svgShowLabels=bool(d.get("svgShowLabels", True)),
            svgFillFacets=bool(d.get("svgFillFacets", True)),
            svgShowBorders=bool(d.get("svgShowBorders", True)),
            svgSizeMultiplier=int(d.get("svgSizeMultiplier", 3)),
            svgFontSize=int(d.get("svgFontSize", 50)),
            svgFontColor=str(d.get("svgFontColor", "#333")),
            svgBorderStrokeWidth=float(d.get("svgBorderStrokeWidth", 1.0)),
        )


@dataclass
class Settings:
    # KMeans
    randomSeed: int = 1
    kMeansNrOfClusters: int = 16
    kMeansMinDeltaDifference: float = 1.0
    kMeansClusteringColorSpace: str = "RGB"  # RGB/HSL/LAB
    kMeansColorRestrictions: List[Any] = field(default_factory=list)
    colorAliases: Dict[str, RGB] = field(default_factory=dict)

    # Narrow pixel cleanup
    narrowPixelStripCleanupRuns: int = 3

    # Facet reduction
    removeFacetsSmallerThanNrOfPoints: int = 20
    removeFacetsFromLargeToSmall: bool = True
    maximumNumberOfFacets: int = 10_000_000

    # Border segmentation
    nrOfTimesToHalveBorderSegments: int = 2

    # Resize
    resizeImageIfTooLarge: bool = True
    resizeImageWidth: int = 1024
    resizeImageHeight: int = 1024
    resizeMaxTotalPixels: int = 1_500_000
    resizePreferMaxPixelsOverDimensions: bool = True

    # Debug
    debugStoreFacetPixels: bool = False

    outputProfiles: List[OutputProfile] = field(default_factory=lambda: [
        OutputProfile(name="full", svgShowLabels=True, svgFillFacets=True, svgShowBorders=True, svgSizeMultiplier=3),
        OutputProfile(name="bordersLabels", svgShowLabels=True, svgFillFacets=False, svgShowBorders=True, svgSizeMultiplier=3),
        OutputProfile(name="bordersOnly", svgShowLabels=False, svgFillFacets=False, svgShowBorders=True, svgSizeMultiplier=3),
        OutputProfile(name="colorsOnly", svgShowLabels=False, svgFillFacets=True, svgShowBorders=False, svgSizeMultiplier=3),
    ])

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Settings":
        s = Settings()
        for k, v in d.items():
            if k == "outputProfiles" and isinstance(v, list):
                s.outputProfiles = [OutputProfile.from_dict(p) for p in v]
            elif hasattr(s, k):
                setattr(s, k, v)
        return s

    def get_profile(self, name: str) -> OutputProfile:
        for p in self.outputProfiles:
            if p.name == name:
                return p
        return self.outputProfiles[0] if self.outputProfiles else OutputProfile()
