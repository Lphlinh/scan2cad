"""Geometry measurement helpers independent from CAD and vision modules."""

from __future__ import annotations

import math
from typing import Any, Sequence


CENTER_TOLERANCE_MM = 0.2
RADIUS_TOLERANCE_MM = 1.0
DISTANCE_TOLERANCE_MM = 1.0
BBOX_TOLERANCE_MM = 1.0


def _point(point: Sequence[float], name: str) -> tuple[float, float]:
    if len(point) != 2:
        raise ValueError(f"{name} must contain exactly 2 values.")
    x = float(point[0])
    y = float(point[1])
    if not math.isfinite(x) or not math.isfinite(y):
        raise ValueError(f"{name} must contain finite coordinates.")
    return x, y


def _positive_number(value: float, name: str) -> float:
    number = float(value)
    if not math.isfinite(number) or number < 0.0:
        raise ValueError(f"{name} must be a non-negative finite number.")
    return number


def _average(values: list[float]) -> float:
    return float(sum(values) / len(values)) if values else 0.0


def _circle_center(circle: Any) -> tuple[float, float]:
    if isinstance(circle, dict):
        if "center" in circle:
            return _point(circle["center"], "circle.center")
        if "cx" in circle and "cy" in circle:
            return _point((circle["cx"], circle["cy"]), "circle center")
    if hasattr(circle, "cx") and hasattr(circle, "cy"):
        return _point((circle.cx, circle.cy), "circle center")
    raise ValueError("circle must provide center or cx/cy.")


def _circle_radius(circle: Any) -> float:
    if isinstance(circle, dict):
        if "radius" in circle:
            return _positive_number(circle["radius"], "circle.radius")
        if "r" in circle:
            return _positive_number(circle["r"], "circle.r")
    if hasattr(circle, "radius"):
        return _positive_number(circle.radius, "circle.radius")
    raise ValueError("circle must provide radius or r.")


def circle_center_error(expected_center: Sequence[float], actual_center: Sequence[float]) -> float:
    """Return Euclidean center error in millimeters."""
    expected = _point(expected_center, "expected_center")
    actual = _point(actual_center, "actual_center")
    return float(math.hypot(actual[0] - expected[0], actual[1] - expected[1]))


def circle_radius_error(expected_radius: float, actual_radius: float) -> float:
    """Return absolute radius error in millimeters."""
    expected = _positive_number(expected_radius, "expected_radius")
    actual = _positive_number(actual_radius, "actual_radius")
    return float(abs(actual - expected))


def distance_error(expected_distance: float, actual_distance: float) -> float:
    """Return absolute distance error in millimeters."""
    expected = _positive_number(expected_distance, "expected_distance")
    actual = _positive_number(actual_distance, "actual_distance")
    return float(abs(actual - expected))


def bbox_error(expected_bbox: Sequence[float], actual_bbox: Sequence[float]) -> dict[str, Any]:
    """Compare two bounding boxes in millimeters."""
    if len(expected_bbox) != 4 or len(actual_bbox) != 4:
        raise ValueError("bbox must be (min_x, min_y, max_x, max_y).")

    expected = tuple(float(value) for value in expected_bbox)
    actual = tuple(float(value) for value in actual_bbox)
    if not all(math.isfinite(value) for value in expected + actual):
        raise ValueError("bbox values must be finite.")

    coordinate_errors = [abs(expected[i] - actual[i]) for i in range(4)]
    expected_width = expected[2] - expected[0]
    expected_height = expected[3] - expected[1]
    actual_width = actual[2] - actual[0]
    actual_height = actual[3] - actual[1]

    return {
        "coordinate_error_avg": _average(coordinate_errors),
        "coordinate_error_max": max(coordinate_errors) if coordinate_errors else 0.0,
        "width_error": abs(actual_width - expected_width),
        "height_error": abs(actual_height - expected_height),
        "pass": max(coordinate_errors) <= BBOX_TOLERANCE_MM if coordinate_errors else True,
    }


def overall_accuracy(expected_circles: Sequence[Any], actual_circles: Sequence[Any]) -> dict[str, Any]:
    """Summarize circle measurement accuracy."""
    pair_count = min(len(expected_circles), len(actual_circles))
    center_errors: list[float] = []
    radius_errors: list[float] = []
    circle_results: list[dict[str, Any]] = []

    for index in range(pair_count):
        expected = expected_circles[index]
        actual = actual_circles[index]
        center_error = circle_center_error(_circle_center(expected), _circle_center(actual))
        radius_error = circle_radius_error(_circle_radius(expected), _circle_radius(actual))
        passed = center_error <= CENTER_TOLERANCE_MM and radius_error <= RADIUS_TOLERANCE_MM

        center_errors.append(center_error)
        radius_errors.append(radius_error)
        circle_results.append(
            {
                "index": index + 1,
                "center_error": center_error,
                "radius_error": radius_error,
                "pass": passed,
            }
        )

    missing = max(0, len(expected_circles) - len(actual_circles))
    extra = max(0, len(actual_circles) - len(expected_circles))
    circle_fail = sum(1 for result in circle_results if not result["pass"]) + missing + extra
    circle_pass = sum(1 for result in circle_results if result["pass"])

    return {
        "circle_pass": circle_pass,
        "circle_fail": circle_fail,
        "avg_center_error": _average(center_errors),
        "max_center_error": max(center_errors) if center_errors else 0.0,
        "avg_radius_error": _average(radius_errors),
        "max_radius_error": max(radius_errors) if radius_errors else 0.0,
        "missing": missing,
        "extra": extra,
        "overall_pass": circle_fail == 0,
        "circles": circle_results,
    }
