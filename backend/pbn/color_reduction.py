from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple, Any
import numpy as np

from .settings import Settings
from .types import ColorMapResult

# --- Color conversions (ported conceptually from src/lib/colorconversion usage) ---

def rgb_to_hsl(rgb: np.ndarray) -> np.ndarray:
    x = rgb.astype(np.float32) / 255.0
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    delta = cmax - cmin

    l = (cmax + cmin) / 2.0
    s = np.zeros_like(l)
    mask = delta > 1e-8
    s[mask] = delta[mask] / (1.0 - np.abs(2.0 * l[mask] - 1.0))

    h = np.zeros_like(l)
    idx = mask & (cmax == r)
    h[idx] = ((g[idx] - b[idx]) / delta[idx]) % 6.0
    idx = mask & (cmax == g)
    h[idx] = ((b[idx] - r[idx]) / delta[idx]) + 2.0
    idx = mask & (cmax == b)
    h[idx] = ((r[idx] - g[idx]) / delta[idx]) + 4.0
    h = (h * 60.0) % 360.0
    return np.stack([h, s, l], axis=-1)


def hsl_to_rgb(hsl: np.ndarray) -> np.ndarray:
    # h in [0..360), s,l in [0..1]
    h = hsl[..., 0] / 360.0
    s = hsl[..., 1]
    l = hsl[..., 2]

    def hue2rgb(p, q, t):
        t = np.mod(t, 1.0)
        return np.where(
            t < 1/6, p + (q - p) * 6 * t,
            np.where(
                t < 1/2, q,
                np.where(
                    t < 2/3, p + (q - p) * (2/3 - t) * 6,
                    p
                )
            )
        )

    q = np.where(l < 0.5, l * (1 + s), l + s - l * s)
    p = 2 * l - q

    r = hue2rgb(p, q, h + 1/3)
    g = hue2rgb(p, q, h)
    b = hue2rgb(p, q, h - 1/3)

    rgb = np.stack([r, g, b], axis=-1)
    return np.clip(rgb * 255.0, 0, 255)


def _srgb_to_linear(c: np.ndarray) -> np.ndarray:
    a = 0.055
    return np.where(c <= 0.04045, c / 12.92, ((c + a) / (1.0 + a)) ** 2.4)


def _linear_to_srgb(c: np.ndarray) -> np.ndarray:
    a = 0.055
    return np.where(c <= 0.0031308, 12.92 * c, (1.0 + a) * np.power(c, 1/2.4) - a)


def _f_xyz(t: np.ndarray) -> np.ndarray:
    delta = 6/29
    return np.where(t > delta**3, np.cbrt(t), t / (3 * delta**2) + 4/29)


def _f_inv_xyz(t: np.ndarray) -> np.ndarray:
    delta = 6/29
    return np.where(t > delta, t**3, 3 * delta**2 * (t - 4/29))


def rgb_to_lab(rgb: np.ndarray) -> np.ndarray:
    x = rgb.astype(np.float32) / 255.0
    r_lin = _srgb_to_linear(x[..., 0])
    g_lin = _srgb_to_linear(x[..., 1])
    b_lin = _srgb_to_linear(x[..., 2])

    X = 0.4124564 * r_lin + 0.3575761 * g_lin + 0.1804375 * b_lin
    Y = 0.2126729 * r_lin + 0.7151522 * g_lin + 0.0721750 * b_lin
    Z = 0.0193339 * r_lin + 0.1191920 * g_lin + 0.9503041 * b_lin

    Xn, Yn, Zn = 0.95047, 1.00000, 1.08883
    fx = _f_xyz(X / Xn)
    fy = _f_xyz(Y / Yn)
    fz = _f_xyz(Z / Zn)

    L = 116 * fy - 16
    a = 500 * (fx - fy)
    b = 200 * (fy - fz)

    return np.stack([L, a, b], axis=-1)


def lab_to_rgb(lab: np.ndarray) -> np.ndarray:
    L = lab[..., 0]
    a = lab[..., 1]
    b = lab[..., 2]

    fy = (L + 16) / 116.0
    fx = fy + (a / 500.0)
    fz = fy - (b / 200.0)

    Xn, Yn, Zn = 0.95047, 1.00000, 1.08883
    X = Xn * _f_inv_xyz(fx)
    Y = Yn * _f_inv_xyz(fy)
    Z = Zn * _f_inv_xyz(fz)

    r_lin = 3.2404542 * X - 1.5371385 * Y - 0.4985314 * Z
    g_lin = -0.9692660 * X + 1.8760108 * Y + 0.0415560 * Z
    b_lin = 0.0556434 * X - 0.2040259 * Y + 1.0572252 * Z

    rgb = np.stack([r_lin, g_lin, b_lin], axis=-1)
    rgb = np.clip(rgb, 0.0, 1.0)
    srgb = _linear_to_srgb(rgb)
    return np.clip(srgb * 255.0, 0, 255)


def _normalize_restrictions(settings: Settings) -> Optional[np.ndarray]:
    if not settings.kMeansColorRestrictions:
        return None
    out: List[List[int]] = []
    for item in settings.kMeansColorRestrictions:
        if isinstance(item, str) and item in settings.colorAliases:
            out.append(list(settings.colorAliases[item]))
        elif isinstance(item, (list, tuple)) and len(item) == 3:
            out.append([int(item[0]), int(item[1]), int(item[2])])
    return np.array(out, dtype=np.uint8) if out else None


def _to_space(rgb: np.ndarray, space: str) -> np.ndarray:
    s = (space or 'RGB').upper()
    if s == 'RGB':
        return rgb.astype(np.float32)
    if s == 'HSL':
        return rgb_to_hsl(rgb.astype(np.float32))
    if s == 'LAB':
        return rgb_to_lab(rgb.astype(np.float32))
    return rgb.astype(np.float32)


def _from_space(values: np.ndarray, space: str) -> np.ndarray:
    s = (space or 'RGB').upper()
    if s == 'RGB':
        return values
    if s == 'HSL':
        return hsl_to_rgb(values)
    if s == 'LAB':
        return lab_to_rgb(values)
    return values


@dataclass
class KMeansResult:
    centroids_values: np.ndarray  # (K,D)
    labels_unique: np.ndarray     # (M,) assignments for unique colors
    delta: float
    iterations: int


def _weighted_kmeans(data: np.ndarray, weights: np.ndarray, k: int, seed: int, min_delta: float, max_iter: int = 100) -> KMeansResult:
    rng = np.random.default_rng(seed)
    m = data.shape[0]
    k = max(1, min(int(k), m))

    # init: pick k unique points
    idx = rng.choice(m, size=k, replace=(k > m))
    centroids = data[idx].astype(np.float32).copy()

    last = centroids.copy()
    it = 0
    delta = float('inf')
    labels = np.zeros((m,), dtype=np.int32)

    while it < max_iter:
        it += 1
        # assign
        diff = data[:, None, :] - centroids[None, :, :]
        dist2 = np.sum(diff * diff, axis=2)
        labels = np.argmin(dist2, axis=1).astype(np.int32)

        # recompute weighted means
        new_centroids = np.zeros_like(centroids)
        wsum = np.zeros((k,), dtype=np.float32)
        for ci in range(k):
            mask = labels == ci
            if not np.any(mask):
                # reseed empty cluster
                ridx = rng.integers(0, m)
                new_centroids[ci] = data[ridx]
                wsum[ci] = 1.0
            else:
                w = weights[mask].astype(np.float32)
                pts = data[mask].astype(np.float32)
                wsum_ci = float(np.sum(w))
                new_centroids[ci] = np.sum(pts * w[:, None], axis=0) / max(wsum_ci, 1e-12)
                wsum[ci] = wsum_ci

        # delta like original currentDeltaDistanceDifference: average centroid movement
        delta = float(np.mean(np.linalg.norm(new_centroids - last, axis=1)))
        centroids = new_centroids
        last = new_centroids
        if delta <= float(min_delta):
            break

    return KMeansResult(centroids_values=centroids, labels_unique=labels, delta=delta, iterations=it)


def build_color_distance_matrix(colors_by_index_rgb: np.ndarray) -> np.ndarray:
    c = colors_by_index_rgb.astype(np.float32)
    diff = c[:, None, :] - c[None, :, :]
    return np.sqrt(np.sum(diff * diff, axis=2)).astype(np.float32)


def apply_kmeans_clustering_original_like(img_rgb: np.ndarray, settings: Settings) -> Tuple[np.ndarray, KMeansResult]:
    """Original-like behavior from src/colorreductionmanagement.ts:
    - Chop off last bits (bitsToChopOff=2) to group nearby colors
    - Cluster UNIQUE colors with weight = count/total
    - Map each unique color group to centroid color
    """
    h, w, _ = img_rgb.shape
    total = h * w

    bits_to_chop = 2  # matches original bitsToChopOff in applyKMeansClustering
    q = (img_rgb >> bits_to_chop) << bits_to_chop
    flat = q.reshape(-1, 3)

    keys = (flat[:, 0].astype(np.uint32) << 16) | (flat[:, 1].astype(np.uint32) << 8) | flat[:, 2].astype(np.uint32)
    uniq_keys, inverse, counts = np.unique(keys, return_inverse=True, return_counts=True)

    uniq_rgb = np.stack([(uniq_keys >> 16) & 255, (uniq_keys >> 8) & 255, uniq_keys & 255], axis=1).astype(np.uint8)
    weights = counts.astype(np.float32) / float(total)

    space = settings.kMeansClusteringColorSpace
    data = _to_space(uniq_rgb, space)

    # seed logic: randomSeed==0 -> unix time
    seed = int(settings.randomSeed)
    if seed == 0:
        seed = int(np.floor(np.datetime64('now').astype('datetime64[s]').astype(int)))

    km = _weighted_kmeans(data, weights, int(settings.kMeansNrOfClusters), seed, float(settings.kMeansMinDeltaDifference), max_iter=200)

    # Convert centroid values to RGB (same idea as updateKmeansOutputImageData: centroid.values -> rgb via conversion)
    centroids_rgb = _from_space(km.centroids_values, space)
    centroids_rgb = np.floor(np.clip(centroids_rgb, 0, 255)).astype(np.uint8)

    # Color restrictions: original chooses closest restricted color by LAB distance
    restrictions = _normalize_restrictions(settings)
    if restrictions is not None and len(restrictions) > 0:
        # precompute LAB of restrictions
        rest_lab = rgb_to_lab(restrictions.astype(np.float32))
        for i in range(centroids_rgb.shape[0]):
            c_lab = rgb_to_lab(centroids_rgb[i].astype(np.float32))
            d = np.sqrt(np.sum((rest_lab - c_lab[None, :]) ** 2, axis=1))
            j = int(np.argmin(d))
            centroids_rgb[i] = restrictions[j]

    # Map each unique color to its centroid color
    out_rgb_per_unique = centroids_rgb[km.labels_unique]

    out_flat = out_rgb_per_unique[inverse]
    out_img = out_flat.reshape(h, w, 3)
    return out_img, km


def create_color_map_from_rgb(kmeans_rgb_img: np.ndarray) -> ColorMapResult:
    h, w, _ = kmeans_rgb_img.shape
    flat = kmeans_rgb_img.reshape(-1, 3).astype(np.uint8)
    keys = (flat[:, 0].astype(np.uint32) << 16) | (flat[:, 1].astype(np.uint32) << 8) | flat[:, 2].astype(np.uint32)
    uniq_keys, inverse = np.unique(keys, return_inverse=True)
    colors = np.stack([(uniq_keys >> 16) & 255, (uniq_keys >> 8) & 255, uniq_keys & 255], axis=1).astype(np.uint8)
    idx_map = inverse.reshape(h, w).astype(np.int32)
    return ColorMapResult(imgColorIndices=idx_map, colorsByIndex=colors, width=w, height=h)


def build_color_map(img_rgb: np.ndarray, settings: Settings) -> tuple[ColorMapResult, Any]:
    """Compatibility wrapper used by pipeline."""
    out_img, km = apply_kmeans_clustering_original_like(img_rgb, settings)
    cmap = create_color_map_from_rgb(out_img)
    return cmap, km
