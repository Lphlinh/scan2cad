"""Circle fitting utilities for the future geometry engine."""

from __future__ import annotations

import math

import numpy as np


def _normalize_points(points):
    arr = np.asarray(points, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 2:
        raise ValueError("points must be an Nx2 array-like.")
    if arr.shape[0] < 3:
        raise ValueError("at least 3 points are required.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("points must contain only finite numbers.")
    if np.unique(arr, axis=0).shape[0] < 3:
        raise ValueError("at least 3 unique points are required.")
    if np.linalg.matrix_rank(arr - np.mean(arr, axis=0)) < 2:
        raise ValueError("points must not be collinear.")
    return arr


def _circle_from_three_points(p1, p2, p3):
    ax, ay = p1
    bx, by = p2
    cx, cy = p3
    det = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(det) < 1e-12:
        return None

    a2 = ax * ax + ay * ay
    b2 = bx * bx + by * by
    c2 = cx * cx + cy * cy
    center_x = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / det
    center_y = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / det
    radius = math.hypot(ax - center_x, ay - center_y)
    if not math.isfinite(radius) or radius <= 0.0:
        return None
    return center_x, center_y, radius


def _residual(points, cx, cy, radius):
    distances = np.hypot(points[:, 0] - cx, points[:, 1] - cy)
    errors = distances - radius
    return float(np.sqrt(np.mean(errors * errors)))


def fit_circle_taubin(points):
    """Fit a circle with Taubin's algebraic method."""
    arr = _normalize_points(points)
    centroid = np.mean(arr, axis=0)
    centered = arr - centroid
    x = centered[:, 0]
    y = centered[:, 1]
    z = x * x + y * y
    z_mean = np.mean(z)

    if z_mean <= 0.0 or not np.isfinite(z_mean):
        raise ValueError("points do not define a valid circle radius.")

    data = np.column_stack((z - z_mean, x, y))
    _, _, vh = np.linalg.svd(data, full_matrices=False)
    coeff = vh[-1, :]

    if abs(coeff[0]) < 1e-12:
        system = np.column_stack((2.0 * x, 2.0 * y, np.ones(arr.shape[0])))
        solution, _, _, _ = np.linalg.lstsq(system, z, rcond=None)
        uc, vc, radius_term = solution
        radius_sq = radius_term + uc * uc + vc * vc
    else:
        uc = -coeff[1] / (2.0 * coeff[0])
        vc = -coeff[2] / (2.0 * coeff[0])
        radius_sq = z_mean + uc * uc + vc * vc

    if not np.isfinite(radius_sq) or radius_sq <= 0.0:
        raise ValueError("fitted radius is not valid.")

    radius = float(math.sqrt(radius_sq))
    cx = float(uc + centroid[0])
    cy = float(vc + centroid[1])
    residual = _residual(arr, cx, cy, radius)

    if not all(math.isfinite(value) for value in (cx, cy, radius, residual)):
        raise ValueError("circle fit produced non-finite values.")
    if radius <= 0.0:
        raise ValueError("fitted radius is not valid.")

    return cx, cy, radius, residual


def fit_circle_ransac(points, max_iterations=300, tolerance=2.0):
    """Fit a circle with RANSAC outlier filtering, then Taubin refinement."""
    arr = _normalize_points(points)
    if max_iterations <= 0:
        raise ValueError("max_iterations must be positive.")
    if tolerance <= 0.0:
        raise ValueError("tolerance must be positive.")

    rng = np.random.default_rng(0)
    best_inliers = None
    best_count = 0
    best_residual = math.inf
    indices = np.arange(arr.shape[0])

    for _ in range(int(max_iterations)):
        sample_idx = rng.choice(indices, size=3, replace=False)
        candidate = _circle_from_three_points(arr[sample_idx[0]], arr[sample_idx[1]], arr[sample_idx[2]])
        if candidate is None:
            continue

        cx, cy, radius = candidate
        distances = np.hypot(arr[:, 0] - cx, arr[:, 1] - cy)
        errors = np.abs(distances - radius)
        inliers = errors <= tolerance
        count = int(np.count_nonzero(inliers))

        if count < 3:
            continue

        candidate_residual = float(np.sqrt(np.mean(errors[inliers] * errors[inliers])))
        if count > best_count or (count == best_count and candidate_residual < best_residual):
            best_inliers = inliers
            best_count = count
            best_residual = candidate_residual

    if best_inliers is None or best_count < 3:
        cx, cy, radius, residual = fit_circle_taubin(arr)
        return cx, cy, radius, residual, 1.0

    inlier_points = arr[best_inliers]
    cx, cy, radius, residual = fit_circle_taubin(inlier_points)
    inlier_ratio = float(best_count / arr.shape[0])
    return cx, cy, radius, residual, inlier_ratio


def _arc_span_radians(points, cx, cy):
    angles = np.unwrap(np.arctan2(points[:, 1] - cy, points[:, 0] - cx))
    return float(np.max(angles) - np.min(angles))


def _best_arc_window_sizes(point_count):
    min_points = max(12, int(math.ceil(point_count * 0.12)))
    candidates = [
        min_points,
        int(math.ceil(point_count * 0.18)),
        int(math.ceil(point_count * 0.25)),
        int(math.ceil(point_count * 0.33)),
        int(math.ceil(point_count * 0.50)),
        int(math.ceil(point_count * 0.66)),
        point_count,
    ]
    return sorted({size for size in candidates if 3 <= size <= point_count})


def fit_circle_best_arc(points):
    """Fit a circle from the most stable low-residual contour arc."""
    arr = _normalize_points(points)
    point_count = arr.shape[0]
    best = None
    best_score = math.inf
    min_arc_points = max(12, int(math.ceil(point_count * 0.12)))
    min_arc_span = 0.35

    is_closed = np.linalg.norm(arr[0] - arr[-1]) <= 2.0
    scan_points = np.vstack((arr, arr[:-1])) if is_closed else arr

    for window_size in _best_arc_window_sizes(point_count):
        if window_size < min_arc_points:
            continue
        max_start = point_count if is_closed else point_count - window_size + 1
        if max_start <= 0:
            continue

        step = max(1, window_size // 8)
        for start in range(0, max_start, step):
            segment = scan_points[start : start + window_size]
            if segment.shape[0] != window_size:
                continue
            try:
                cx, cy, radius, residual, inlier_ratio = fit_circle_ransac(
                    segment,
                    max_iterations=200,
                    tolerance=2.0,
                )
            except ValueError:
                continue

            arc_span = _arc_span_radians(segment, cx, cy)
            if arc_span < min_arc_span:
                continue

            point_bonus = 1.0 / math.sqrt(window_size)
            span_bonus = 1.0 / max(arc_span, 1e-6)
            outlier_penalty = 1.0 - inlier_ratio
            score = residual + 0.15 * point_bonus + 0.05 * span_bonus + 0.50 * outlier_penalty

            if score < best_score:
                best_score = score
                best = (cx, cy, radius, residual, inlier_ratio, int(window_size))

    if best is None:
        cx, cy, radius, residual, inlier_ratio = fit_circle_ransac(arr)
        return cx, cy, radius, residual, inlier_ratio, int(point_count)

    return best


def is_circle_candidate(points, max_residual, min_inlier_ratio):
    """Return True when points are good enough to export as a CIRCLE."""
    if max_residual < 0.0:
        raise ValueError("max_residual must be non-negative.")
    if not 0.0 <= min_inlier_ratio <= 1.0:
        raise ValueError("min_inlier_ratio must be between 0 and 1.")

    try:
        _, _, radius, residual, inlier_ratio = fit_circle_ransac(points, tolerance=max_residual)
    except ValueError:
        return False

    return radius > 0.0 and residual <= max_residual and inlier_ratio >= min_inlier_ratio