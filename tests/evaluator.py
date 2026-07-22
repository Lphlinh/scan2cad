"""Geometry accuracy evaluators for Scan2CAD V21 tests."""

from __future__ import annotations

import math

import numpy as np

from geometry.circle_detector import fit_circle_ransac


CENTER_TOLERANCE_MM = 0.2
RADIUS_TOLERANCE_MM = 1.0
LENGTH_TOLERANCE_MM = 1.0


def _point(point):
    arr = np.asarray(point, dtype=float)
    if arr.shape != (2,):
        raise ValueError("point must contain exactly 2 values.")
    if not np.all(np.isfinite(arr)):
        raise ValueError("point values must be finite.")
    return arr


def _finite_number(value, name):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"{name} must be finite.")
    return number


def _circle(circle, name):
    required = ("cx", "cy", "r")
    if not isinstance(circle, dict):
        raise ValueError(f"{name} must be a dictionary.")
    missing = [key for key in required if key not in circle]
    if missing:
        raise ValueError(f"{name} is missing keys: {', '.join(missing)}.")

    cx = _finite_number(circle["cx"], f"{name}.cx")
    cy = _finite_number(circle["cy"], f"{name}.cy")
    radius = _finite_number(circle["r"], f"{name}.r")
    if radius <= 0.0:
        raise ValueError(f"{name}.r must be positive.")
    return {"cx": cx, "cy": cy, "r": radius}


def distance(p1, p2):
    """Return the Euclidean distance between two 2D points."""
    a = _point(p1)
    b = _point(p2)
    return float(np.hypot(a[0] - b[0], a[1] - b[1]))


def circle_error(predicted, expected):
    """Compare predicted and expected circles using V21 tolerances."""
    pred = _circle(predicted, "predicted")
    exp = _circle(expected, "expected")
    center_error = distance((pred["cx"], pred["cy"]), (exp["cx"], exp["cy"]))
    radius_error = abs(pred["r"] - exp["r"])
    pass_center = center_error <= CENTER_TOLERANCE_MM
    pass_radius = radius_error <= RADIUS_TOLERANCE_MM

    return {
        "center_error": float(center_error),
        "radius_error": float(radius_error),
        "pass_center": bool(pass_center),
        "pass_radius": bool(pass_radius),
        "pass_overall": bool(pass_center and pass_radius),
    }


def length_error(predicted_length, expected_length):
    """Compare a predicted length against the 1 mm tolerance."""
    predicted = _finite_number(predicted_length, "predicted_length")
    expected = _finite_number(expected_length, "expected_length")
    if predicted < 0.0 or expected < 0.0:
        raise ValueError("length values must be non-negative.")

    error = abs(predicted - expected)
    return {
        "error": float(error),
        "pass": bool(error <= LENGTH_TOLERANCE_MM),
    }


def evaluate_circle_fit(points, expected_circle):
    """Fit a circle from points and compare it with an expected circle."""
    expected = _circle(expected_circle, "expected_circle")
    cx, cy, radius, residual, inlier_ratio = fit_circle_ransac(points)
    predicted = {"cx": cx, "cy": cy, "r": radius}
    errors = circle_error(predicted, expected)

    return {
        "fit": predicted,
        "residual": float(residual),
        "inlier_ratio": float(inlier_ratio),
        "center_error": errors["center_error"],
        "radius_error": errors["radius_error"],
        "pass_center": errors["pass_center"],
        "pass_radius": errors["pass_radius"],
        "pass_overall": errors["pass_overall"],
    }