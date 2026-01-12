"""PATCH 6 note

Update your pipeline to call:

from .facet_border_tracer import trace_borders_original_like
from .border_segmenter import build_segments_from_border_path

... after facet reduction:
    trace_borders_original_like(facets_res)
    build_segments_from_border_path(facets_res, settings)

This is a stepping stone toward full TS parity (complete getPath logic + segment matching).
"""
