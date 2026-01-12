from __future__ import annotations

import numpy as np


def narrow_pixel_strip_cleanup(img_color_indices: np.ndarray, color_distances: np.ndarray) -> int:
    h, w = img_color_indices.shape
    changed = 0

    for y in range(1, h - 1):
        for x in range(1, w - 1):
            cur = int(img_color_indices[y, x])
            top = int(img_color_indices[y - 1, x])
            bottom = int(img_color_indices[y + 1, x])
            left = int(img_color_indices[y, x - 1])
            right = int(img_color_indices[y, x + 1])

            # single pixel case: do nothing
            if cur != top and cur != bottom and cur != left and cur != right:
                continue

            if cur != top and cur != bottom:
                d_top = float(color_distances[cur, top])
                d_bottom = float(color_distances[cur, bottom])
                img_color_indices[y, x] = top if d_top < d_bottom else bottom
                changed += 1
            elif cur != left and cur != right:
                d_left = float(color_distances[cur, left])
                d_right = float(color_distances[cur, right])
                img_color_indices[y, x] = left if d_left < d_right else right
                changed += 1

    return changed
