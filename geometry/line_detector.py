"""Line detection helpers for the V21 geometry engine."""

from __future__ import annotations

import math

import numpy as np


def _as_points(points):
    arr = np.asarray(points, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != 2:
        raise ValueError("points must be an Nx2 array-like.")
    if arr.shape[0] < 2:
        raise ValueError("at least 2 points are required.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("points must contain only finite numbers.")
    if np.unique(arr, axis=0).shape[0] < 2:
        raise ValueError("at least 2 unique points are required.")
    return arr


def _distance(p1, p2):
    return float(np.hypot(p2[0] - p1[0], p2[1] - p1[1]))


def _point_line_distances(points, point, direction):
    vectors = points - point
    return np.abs(vectors[:, 0] * direction[1] - vectors[:, 1] * direction[0])


def fit_line_least_squares(points):
    """Fit an orthogonal least-squares line to 2D points."""
    arr = _as_points(points)
    centroid = np.mean(arr, axis=0)
    centered = arr - centroid
    _, singular_values, vh = np.linalg.svd(centered, full_matrices=False)

    if singular_values[0] <= 1e-12:
        raise ValueError("points do not define a valid line.")

    direction = vh[0]
    direction_norm = float(np.hypot(direction[0], direction[1]))
    if direction_norm <= 1e-12:
        raise ValueError("line direction is not valid.")
    direction = direction / direction_norm

    distances = _point_line_distances(arr, centroid, direction)
    projections = centered @ direction
    length = float(np.max(projections) - np.min(projections))
    if length <= 0.0:
        raise ValueError("line length is not valid.")

    return {
        "point": (float(centroid[0]), float(centroid[1])),
        "direction": (float(direction[0]), float(direction[1])),
        "residual_rms": float(np.sqrt(np.mean(distances * distances))),
        "max_deviation": float(np.max(distances)),
        "length": length,
    }


def is_line_candidate(points, max_rms=1.0, max_deviation=2.0, min_length=20.0):
    """Return True when points are straight enough to export as LINE."""
    if max_rms < 0.0:
        raise ValueError("max_rms must be non-negative.")
    if max_deviation < 0.0:
        raise ValueError("max_deviation must be non-negative.")
    if min_length < 0.0:
        raise ValueError("min_length must be non-negative.")

    try:
        fit = fit_line_least_squares(points)
    except ValueError:
        return False

    return (
        fit["residual_rms"] <= max_rms
        and fit["max_deviation"] <= max_deviation
        and fit["length"] >= min_length
    )


def _perpendicular_distances(points, start, end):
    line = end - start
    line_length = float(np.hypot(line[0], line[1]))
    if line_length <= 1e-12:
        return np.hypot(points[:, 0] - start[0], points[:, 1] - start[1])
    return np.abs(line[0] * (start[1] - points[:, 1]) - line[1] * (start[0] - points[:, 0])) / line_length


def _rdp_indices(points, start_idx, end_idx, tolerance):
    if end_idx <= start_idx + 1:
        return [start_idx, end_idx]

    segment = points[start_idx : end_idx + 1]
    distances = _perpendicular_distances(segment, points[start_idx], points[end_idx])
    local_idx = int(np.argmax(distances))
    max_distance = float(distances[local_idx])

    if max_distance <= tolerance:
        return [start_idx, end_idx]

    split_idx = start_idx + local_idx
    left = _rdp_indices(points, start_idx, split_idx, tolerance)
    right = _rdp_indices(points, split_idx, end_idx, tolerance)
    return left[:-1] + right


def split_polyline_to_lines(points, tolerance=2.0, min_length=20.0):
    """Split a polyline into line candidates using Douglas-Peucker."""
    if tolerance < 0.0:
        raise ValueError("tolerance must be non-negative.")
    if min_length < 0.0:
        raise ValueError("min_length must be non-negative.")

    arr = _as_points(points)
    if arr.shape[0] < 3:
        fit = fit_line_least_squares(arr)
        return [fit] if fit["length"] >= min_length else []

    indices = sorted(set(_rdp_indices(arr, 0, arr.shape[0] - 1, tolerance)))
    lines = []
    for start_idx, end_idx in zip(indices[:-1], indices[1:]):
        segment = arr[start_idx : end_idx + 1]
        if segment.shape[0] < 2 or _distance(segment[0], segment[-1]) < min_length:
            continue
        if not is_line_candidate(
            segment,
            max_rms=tolerance,
            max_deviation=tolerance,
            min_length=min_length,
        ):
            continue
        fit = fit_line_least_squares(segment)
        fit["start"] = (float(segment[0][0]), float(segment[0][1]))
        fit["end"] = (float(segment[-1][0]), float(segment[-1][1]))
        fit["point_count"] = int(segment.shape[0])
        lines.append(fit)

    return lines
