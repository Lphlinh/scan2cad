"""Contour analysis helpers for the V21 geometry engine."""

from __future__ import annotations

import math

import numpy as np


def _as_points(points, *, allow_short=False):
    arr = np.asarray(points, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 2:
        raise ValueError("points must be an Nx2 array-like.")
    if arr.shape[0] == 0:
        raise ValueError("points must not be empty.")
    if not allow_short and arr.shape[0] < 3:
        raise ValueError("at least 3 points are required.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("points must contain only finite numbers.")
    return arr


def _point_dist(p1, p2):
    return float(np.hypot(p1[0] - p2[0], p1[1] - p2[1]))


def _is_closed(points):
    if points.shape[0] < 3:
        return False
    min_x, min_y = np.min(points, axis=0)
    max_x, max_y = np.max(points, axis=0)
    diagonal = math.hypot(max_x - min_x, max_y - min_y)
    tolerance = max(diagonal * 0.02, 1e-9)
    return _point_dist(points[0], points[-1]) <= tolerance


def _shoelace_area(points):
    if points.shape[0] < 3:
        return 0.0
    x = points[:, 0]
    y = points[:, 1]
    return float(abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))) * 0.5)


def _perimeter(points, closed):
    if points.shape[0] < 2:
        return 0.0
    distances = np.hypot(np.diff(points[:, 0]), np.diff(points[:, 1]))
    total = float(np.sum(distances))
    if closed:
        total += _point_dist(points[-1], points[0])
    return total


def _centroid(points, area):
    if points.shape[0] < 3 or area <= 1e-12:
        mean = np.mean(points, axis=0)
        return float(mean[0]), float(mean[1])

    x = points[:, 0]
    y = points[:, 1]
    cross = x * np.roll(y, -1) - np.roll(x, -1) * y
    signed_area = float(np.sum(cross) * 0.5)
    if abs(signed_area) <= 1e-12:
        mean = np.mean(points, axis=0)
        return float(mean[0]), float(mean[1])

    cx = float(np.sum((x + np.roll(x, -1)) * cross) / (6.0 * signed_area))
    cy = float(np.sum((y + np.roll(y, -1)) * cross) / (6.0 * signed_area))
    return cx, cy


def _line_metrics(points):
    if points.shape[0] < 3:
        return math.inf, math.inf
    centered = points - np.mean(points, axis=0)
    _, singular_values, _ = np.linalg.svd(centered, full_matrices=False)
    if singular_values[0] <= 1e-12:
        return math.inf, math.inf

    straightness = float(singular_values[-1] / singular_values[0])
    min_x, min_y = np.min(points, axis=0)
    max_x, max_y = np.max(points, axis=0)
    width = max_x - min_x
    height = max_y - min_y
    thinness = float(max(width, height) / max(min(width, height), 1e-12))
    return straightness, thinness


def _rdp(points, epsilon):
    if points.shape[0] <= 2:
        return points

    start = points[0]
    end = points[-1]
    line = end - start
    line_len = float(np.hypot(line[0], line[1]))
    if line_len <= 1e-12:
        distances = np.hypot(points[:, 0] - start[0], points[:, 1] - start[1])
    else:
        numerator = np.abs(line[0] * (start[1] - points[:, 1]) - line[1] * (start[0] - points[:, 0]))
        distances = numerator / line_len

    index = int(np.argmax(distances))
    max_distance = float(distances[index])
    if max_distance <= epsilon:
        return np.vstack((start, end))

    left = _rdp(points[: index + 1], epsilon)
    right = _rdp(points[index:], epsilon)
    return np.vstack((left[:-1], right))


def _has_stable_curvature(points):
    if points.shape[0] < 6:
        return False

    vectors = np.diff(points, axis=0)
    lengths = np.hypot(vectors[:, 0], vectors[:, 1])
    valid = lengths > 1e-9
    vectors = vectors[valid]
    lengths = lengths[valid]
    if vectors.shape[0] < 5:
        return False

    unit = vectors / lengths[:, None]
    dot = np.sum(unit[:-1] * unit[1:], axis=1)
    cross = unit[:-1, 0] * unit[1:, 1] - unit[:-1, 1] * unit[1:, 0]
    angles = np.arctan2(cross, dot)
    abs_angles = np.abs(angles)
    meaningful = abs_angles[abs_angles > 1e-3]
    if meaningful.size < max(3, abs_angles.size // 3):
        return False

    mean_angle = float(np.mean(meaningful))
    if mean_angle <= 0.02:
        return False

    mean_signed = float(np.mean(angles))
    if abs(mean_signed) <= 1e-12:
        return False

    variation = float(np.std(meaningful) / max(mean_angle, 1e-12))
    same_direction_ratio = float(np.count_nonzero(np.sign(angles) == np.sign(mean_signed)) / angles.size)
    return variation <= 1.2 and same_direction_ratio >= 0.7


def analyze_contour(points):
    """Return basic geometric measurements for a contour."""
    arr = _as_points(points, allow_short=True)
    min_x, min_y = np.min(arr, axis=0)
    max_x, max_y = np.max(arr, axis=0)
    width = float(max_x - min_x)
    height = float(max_y - min_y)
    closed = _is_closed(arr)
    area = _shoelace_area(arr) if arr.shape[0] >= 3 else 0.0
    perimeter = _perimeter(arr, closed)
    circularity = 0.0
    if perimeter > 1e-12:
        circularity = float(4.0 * math.pi * area / (perimeter * perimeter))
    aspect_ratio = float(width / height) if height > 1e-12 else math.inf

    return {
        "point_count": int(arr.shape[0]),
        "area": float(area),
        "perimeter": float(perimeter),
        "bbox": (float(min_x), float(min_y), float(max_x), float(max_y)),
        "width": width,
        "height": height,
        "aspect_ratio": aspect_ratio,
        "circularity": circularity,
        "is_closed": bool(closed),
        "centroid": _centroid(arr, area),
    }


def classify_contour(points):
    """Classify a contour into an initial geometry candidate label."""
    try:
        arr = _as_points(points, allow_short=True)
    except ValueError:
        return "invalid"

    if arr.shape[0] < 3 or np.unique(arr, axis=0).shape[0] < 3:
        return "invalid"

    info = analyze_contour(arr)
    if info["perimeter"] <= 1e-12:
        return "invalid"

    if info["is_closed"] and info["circularity"] >= 0.85:
        return "circle_candidate"

    if (
        info["point_count"] >= 20
        and info["circularity"] >= 0.80
        and 0.75 <= info["aspect_ratio"] <= 1.35
        and info["width"] >= 8.0
        and info["height"] >= 8.0
    ):
        return "circle_candidate"

    straightness, thinness = _line_metrics(arr)
    if thinness >= 8.0 and straightness <= 0.08:
        return "line_candidate"

    if not info["is_closed"] and _has_stable_curvature(arr):
        return "arc_candidate"

    diagonal = math.hypot(info["width"], info["height"])
    epsilon = max(diagonal * 0.02, 1e-9)
    simplified = _rdp(arr, epsilon)
    vertex_count = simplified.shape[0]
    if info["is_closed"] and 3 <= vertex_count <= 12:
        return "polygon_candidate"

    return "freeform"


def debug_contour_features(points):
    """Return contour measurements plus the current classification label."""
    features = analyze_contour(points)
    features["classify_label"] = classify_contour(points)
    return features