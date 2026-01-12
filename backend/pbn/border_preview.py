from __future__ import annotations

from PIL import Image, ImageDraw
from .types import FacetResult
from .facet_utils import alive_facets


def borders_preview_image(fr: FacetResult, scale: int = 1) -> Image.Image:
    img = Image.new("RGB", (fr.width * scale, fr.height * scale), (255, 255, 255))
    draw = ImageDraw.Draw(img)

    for facet in alive_facets(fr):
        if not facet.border_loops:
            continue
        for loop in facet.border_loops:
            if len(loop) < 2:
                continue
            pts = [(x * scale, y * scale) for (x, y) in loop]
            draw.line(pts, fill=(0, 0, 0), width=max(1, scale))

    return img
