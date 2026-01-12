from __future__ import annotations

from xml.sax.saxutils import escape
from typing import List, Set

from .settings import OutputProfile
from .facet_utils import alive_facets
from .types import FacetResult, FacetRegion, PathPoint, FacetBoundarySegment


def _rgb_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def _segment_points_to_svg_path(points: List[PathPoint], scale: int, useWalls: bool) -> str:
    if not points or len(points) < 2:
        return ""
    def xy(pp: PathPoint):
        x = pp.getWallX() if useWalls else pp.x
        y = pp.getWallY() if useWalls else pp.y
        return (x * scale, y * scale)

    x0, y0 = xy(points[0])
    d = [f"M {x0} {y0}"]
    for p in points[1:]:
        x, y = xy(p)
        d.append(f"L {x} {y}")
    return " ".join(d)


def facets_to_svg(fr: FacetResult, profile: OutputProfile) -> str:
    scale = max(1, int(profile.svgSizeMultiplier))
    W, H = fr.width * scale, fr.height * scale
    stroke_width = max(0.1, float(profile.svgBorderStrokeWidth) * scale)

    show_facets = "inline" if profile.svgFillFacets else "none"
    show_borders = "inline" if profile.svgShowBorders else "none"
    show_labels = "inline" if profile.svgShowLabels else "none"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
        '<rect width="100%" height="100%" fill="white"/>'
    ]

    # Fills: fallback to no fill if we do bordersOnly; keeping simple.
    parts.append(f'<g id="facets" style="display:{show_facets}">')
    if profile.svgFillFacets:
        for f in alive_facets(fr):
            if f.border_path is None:
                continue
            # Use wall coords for a cleaner polygon outline
            pts = f.border_path
            # Build a closed path
            d = _segment_points_to_svg_path(pts, scale, useWalls=True)
            if d:
                d = d + " Z"
                fill = _rgb_hex(f.colorRGB) if f.colorRGB else "#cccccc"
                parts.append(f'<path d="{d}" fill="{fill}" stroke="none" fill-rule="evenodd"/>')
    parts.append('</g>')

    # Borders: draw unique original segments only once (matching removed duplicates like TS).
    parts.append(f'<g id="borders" style="display:{show_borders}">')
    if profile.svgShowBorders:
        seen: Set[int] = set()
        for f in alive_facets(fr):
            if not f.borderSegments:
                continue
            for bs in f.borderSegments:
                if bs is None:
                    continue
                seg = bs.originalSegment
                sid = id(seg)
                if sid in seen:
                    continue
                seen.add(sid)

                pts = seg.points
                # Apply reverseOrder when drawing for the segment-owner? In TS, reverseOrder applies to neighbour facet view.
                # The original segment is stored in correct order, so draw as stored.
                d = _segment_points_to_svg_path(pts, scale, useWalls=True)
                if d:
                    parts.append(f'<path d="{d}" fill="none" stroke="#000" stroke-width="{stroke_width}" stroke-linejoin="round" stroke-linecap="round"/>')

    parts.append('</g>')

    # Labels
    parts.append(f'<g id="labels" style="display:{show_labels}">')
    for f in alive_facets(fr):
        if not f.label:
            continue
        lx, ly = f.label_pos
        lx *= scale
        ly *= scale
        parts.append(
            f'<text x="{lx}" y="{ly}" text-anchor="middle" dominant-baseline="middle" '
            f'font-size="{profile.svgFontSize}" fill="{profile.svgFontColor}" '
            f'font-family="Arial, sans-serif">{escape(str(f.label))}</text>'
        )
    parts.append('</g>')

    parts.append('</svg>')
    return "\n".join(parts)
