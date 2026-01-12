from __future__ import annotations

from io import BytesIO
import math
from PIL import Image
import numpy as np

from .settings import Settings, OutputProfile
from .color_reduction import build_color_map, build_color_distance_matrix
from .narrow_pixel_cleanup import narrow_pixel_strip_cleanup
from .facet_creator import build_facets
from .facet_reducer_voronoi import delete_facet_voronoi
from .facet_geometry_cache import mark_dirty
from .local_rebuilder import local_rebuild_after_deletion

# IMPORTANT: TS-parity border pipeline
from .facet_border_tracer import buildFacetBorderPaths
from .facet_border_segmenter import buildFacetBorderSegments

from .svg_generator import facets_to_svg
from .preview_utils import pil_to_data_url_png, rgb_array_to_pil
from .facet_preview import facet_preview_image
from .border_preview import borders_preview_image
from .facet_utils import alive_facets, count_alive


def _resize_with_constraints(img: Image.Image, settings: Settings) -> Image.Image:
    w, h = img.size
    if not settings.resizeImageIfTooLarge:
        return img

    dim_needs = (w > settings.resizeImageWidth) or (h > settings.resizeImageHeight)
    total_pixels = w * h
    px_needs = settings.resizeMaxTotalPixels > 0 and total_pixels > settings.resizeMaxTotalPixels
    if not (dim_needs or px_needs):
        return img

    scale_dim = min(settings.resizeImageWidth / w, settings.resizeImageHeight / h) if dim_needs else 1.0
    scale_px = math.sqrt(settings.resizeMaxTotalPixels / total_pixels) if px_needs else 1.0
    scale = min(scale_dim, scale_px)

    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))
    return img.resize((new_w, new_h), resample=Image.Resampling.LANCZOS)


def _voronoi_facet_reduction(fr, img_color_indices, color_distances, settings: Settings):
    facets = list(alive_facets(fr))
    facets.sort(key=lambda f: f.pointCount, reverse=True)
    if not settings.removeFacetsFromLargeToSmall:
        facets.reverse()

    for f in facets:
        if f.pointCount < settings.removeFacetsSmallerThanNrOfPoints:
            touched = delete_facet_voronoi(f.id, fr, img_color_indices, color_distances)
            if touched:
                mark_dirty(fr, set(touched), include_one_hop_neighbours=True)
                local_rebuild_after_deletion(fr, img_color_indices, set(touched), margin=2, debug_store_pixels=settings.debugStoreFacetPixels)

    while count_alive(fr) > settings.maximumNumberOfFacets:
        smallest = min(alive_facets(fr), key=lambda ff: ff.pointCount)
        touched = delete_facet_voronoi(smallest.id, fr, img_color_indices, color_distances)
        if not touched:
            break
        mark_dirty(fr, set(touched), include_one_hop_neighbours=True)
        local_rebuild_after_deletion(fr, img_color_indices, set(touched), margin=2, debug_store_pixels=settings.debugStoreFacetPixels)


def process_image_to_result(image_bytes: bytes, settings: Settings, profile: OutputProfile) -> dict:
    steps = []

    img = Image.open(BytesIO(image_bytes)).convert("RGB")
    img = _resize_with_constraints(img, settings)
    steps.append("resize")

    resized_preview = pil_to_data_url_png(img)
    img_rgb = np.array(img, dtype=np.uint8)

    cmap, km = build_color_map(img_rgb, settings)
    steps.append("kmeans+colormap")

    q_rgb = cmap.colorsByIndex[cmap.imgColorIndices]
    quantized_preview = pil_to_data_url_png(rgb_array_to_pil(q_rgb))

    color_distances = build_color_distance_matrix(cmap.colorsByIndex)

    cleaned = 0
    for _ in range(int(settings.narrowPixelStripCleanupRuns)):
        cleaned += narrow_pixel_strip_cleanup(cmap.imgColorIndices, color_distances)
    steps.append("narrow-pixel-cleanup")

    facets_res = build_facets(cmap, settings)
    steps.append("facet-build")

    facets_preview = pil_to_data_url_png(rgb_array_to_pil(facet_preview_image(facets_res, seed=settings.randomSeed)))

    _voronoi_facet_reduction(facets_res, cmap.imgColorIndices, color_distances, settings)
    steps.append("facet-reduction")

    facets_reduced_preview = pil_to_data_url_png(rgb_array_to_pil(facet_preview_image(facets_res, seed=settings.randomSeed + 1)))

    # --- TS parity border tracing & segmentation ---
    buildFacetBorderPaths(facets_res)
    steps.append("border-tracing:FacetBorderTracer.ts")

    # optional preview (raster) based on border_path loops is not perfect; keep old preview if exists
    # borders_preview uses border_loops, which we don't build here; we still provide a basic placeholder
    borders_preview = pil_to_data_url_png(borders_preview_image(facets_res, scale=1))

    buildFacetBorderSegments(facets_res, int(settings.nrOfTimesToHalveBorderSegments))
    steps.append("border-segmentation:FacetBorderSegmenter.ts")

    svg = facets_to_svg(facets_res, profile)
    steps.append("svg")

    return {
        "svg": svg,
        "previews": {
            "resized": resized_preview,
            "quantized": quantized_preview,
            "facets": facets_preview,
            "facets_reduced": facets_reduced_preview,
            "borders": borders_preview,
        },
        "meta": {
            "width": facets_res.width,
            "height": facets_res.height,
            "palette": cmap.colorsByIndex.tolist(),
            "kmeansIterations": getattr(km, 'iterations', None),
            "narrowCleanupReplaced": cleaned,
            "numFacets": sum(1 for _ in alive_facets(facets_res)),
            "stepsExecuted": steps,
            "borderPipeline": "TS-port (facetBorderTracer.ts + facetBorderSegmenter.ts)",
        }
    }
