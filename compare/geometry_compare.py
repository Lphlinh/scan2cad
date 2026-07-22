"""Compare V21 geometry models without reading or parsing DXF files."""

from __future__ import annotations

import math
from typing import Any, Sequence


CENTER_ERROR_LIMIT = 0.2
RADIUS_ERROR_LIMIT = 1.0
LENGTH_ERROR_LIMIT = 1.0
LINE_DISTANCE_LIMIT = 2.0
BBOX_ERROR_LIMIT = 1.0


def _distance(p1: Sequence[float], p2: Sequence[float]) -> float:
    return float(math.hypot(float(p2[0]) - float(p1[0]), float(p2[1]) - float(p1[1])))


def _average(values: list[float]) -> float:
    return float(sum(values) / len(values)) if values else 0.0


def _circle_center(circle: Any) -> tuple[float, float]:
    return float(circle.cx), float(circle.cy)


def _circle_radius(circle: Any) -> float:
    return float(circle.radius)


def _line_points(line: Any) -> tuple[tuple[float, float], tuple[float, float]]:
    return (float(line.x1), float(line.y1)), (float(line.x2), float(line.y2))


def _line_length(line: Any) -> float:
    start, end = _line_points(line)
    return _distance(start, end)


def _line_angle_deg(line: Any) -> float:
    start, end = _line_points(line)
    return math.degrees(math.atan2(end[1] - start[1], end[0] - start[0]))


def _angle_error_deg(a: float, b: float) -> float:
    diff = abs((a - b + 180.0) % 360.0 - 180.0)
    return float(min(diff, abs(180.0 - diff)))


def _line_midpoint(line: Any) -> tuple[float, float]:
    start, end = _line_points(line)
    return (start[0] + end[0]) / 2.0, (start[1] + end[1]) / 2.0


def _match_by_score(expected_items: Sequence[Any], actual_items: Sequence[Any], score_func) -> list[tuple[int, int]]:
    pairs: list[tuple[float, int, int]] = []
    for expected_index, expected in enumerate(expected_items):
        for actual_index, actual in enumerate(actual_items):
            pairs.append((float(score_func(expected, actual)), expected_index, actual_index))

    matches: list[tuple[int, int]] = []
    used_expected: set[int] = set()
    used_actual: set[int] = set()
    for _, expected_index, actual_index in sorted(pairs, key=lambda row: row[0]):
        if expected_index in used_expected or actual_index in used_actual:
            continue
        matches.append((expected_index, actual_index))
        used_expected.add(expected_index)
        used_actual.add(actual_index)
    return matches


def compare_circles(expected_circles: Sequence[Any], actual_circles: Sequence[Any]) -> dict[str, Any]:
    """Compare circle entities by center and radius."""
    matches = _match_by_score(
        expected_circles,
        actual_circles,
        lambda expected, actual: _distance(_circle_center(expected), _circle_center(actual)),
    )

    center_errors: list[float] = []
    radius_errors: list[float] = []
    match_details: list[dict[str, Any]] = []
    for expected_index, actual_index in matches:
        expected = expected_circles[expected_index]
        actual = actual_circles[actual_index]
        center_error = _distance(_circle_center(expected), _circle_center(actual))
        radius_error = abs(_circle_radius(expected) - _circle_radius(actual))
        center_errors.append(center_error)
        radius_errors.append(radius_error)
        match_details.append(
            {
                "expected_index": expected_index,
                "actual_index": actual_index,
                "center_error": center_error,
                "radius_error": radius_error,
            }
        )

    matched = len(matches)
    return {
        "matched": matched,
        "missing": max(0, len(expected_circles) - matched),
        "extra": max(0, len(actual_circles) - matched),
        "center_error_avg": _average(center_errors),
        "center_error_max": max(center_errors) if center_errors else 0.0,
        "radius_error_avg": _average(radius_errors),
        "radius_error_max": max(radius_errors) if radius_errors else 0.0,
        "matches": match_details,
    }


def compare_lines(expected_lines: Sequence[Any], actual_lines: Sequence[Any]) -> dict[str, Any]:
    """Compare line entities by length, angle, and midpoint distance."""
    matches = _match_by_score(
        expected_lines,
        actual_lines,
        lambda expected, actual: (
            abs(_line_length(expected) - _line_length(actual))
            + _angle_error_deg(_line_angle_deg(expected), _line_angle_deg(actual))
            + _distance(_line_midpoint(expected), _line_midpoint(actual))
        ),
    )

    length_errors: list[float] = []
    angle_errors: list[float] = []
    distance_errors: list[float] = []
    match_details: list[dict[str, Any]] = []
    for expected_index, actual_index in matches:
        expected = expected_lines[expected_index]
        actual = actual_lines[actual_index]
        length_error = abs(_line_length(expected) - _line_length(actual))
        angle_error = _angle_error_deg(_line_angle_deg(expected), _line_angle_deg(actual))
        distance_error = _distance(_line_midpoint(expected), _line_midpoint(actual))
        length_errors.append(length_error)
        angle_errors.append(angle_error)
        distance_errors.append(distance_error)
        match_details.append(
            {
                "expected_index": expected_index,
                "actual_index": actual_index,
                "length_error": length_error,
                "angle_error": angle_error,
                "distance_error": distance_error,
            }
        )

    matched = len(matches)
    return {
        "matched": matched,
        "missing": max(0, len(expected_lines) - matched),
        "extra": max(0, len(actual_lines) - matched),
        "length_error_avg": _average(length_errors),
        "length_error_max": max(length_errors) if length_errors else 0.0,
        "angle_error_avg": _average(angle_errors),
        "angle_error_max": max(angle_errors) if angle_errors else 0.0,
        "distance_error_avg": _average(distance_errors),
        "distance_error_max": max(distance_errors) if distance_errors else 0.0,
        "matches": match_details,
    }


def _bbox_from_geometry(geometry_result: Any) -> tuple[float, float, float, float]:
    xs: list[float] = []
    ys: list[float] = []

    for circle in getattr(geometry_result, "circles", []):
        radius = _circle_radius(circle)
        xs.extend([float(circle.cx) - radius, float(circle.cx) + radius])
        ys.extend([float(circle.cy) - radius, float(circle.cy) + radius])

    for line in getattr(geometry_result, "lines", []):
        start, end = _line_points(line)
        xs.extend([start[0], end[0]])
        ys.extend([start[1], end[1]])

    for arc in getattr(geometry_result, "arcs", []):
        radius = float(arc.radius)
        xs.extend([float(arc.cx) - radius, float(arc.cx) + radius])
        ys.extend([float(arc.cy) - radius, float(arc.cy) + radius])

    if not xs or not ys:
        return 0.0, 0.0, 0.0, 0.0
    return min(xs), min(ys), max(xs), max(ys)


def _as_bbox(value: Any) -> tuple[float, float, float, float]:
    if hasattr(value, "circles") and hasattr(value, "lines") and hasattr(value, "arcs"):
        return _bbox_from_geometry(value)
    if len(value) != 4:
        raise ValueError("bbox must be (min_x, min_y, max_x, max_y).")
    return float(value[0]), float(value[1]), float(value[2]), float(value[3])


def compare_bbox(expected_bbox: Any, actual_bbox: Any) -> dict[str, Any]:
    """Compare two bounding boxes or two GeometryResult objects."""
    expected = _as_bbox(expected_bbox)
    actual = _as_bbox(actual_bbox)
    coordinate_errors = [abs(expected[i] - actual[i]) for i in range(4)]
    expected_width = expected[2] - expected[0]
    expected_height = expected[3] - expected[1]
    actual_width = actual[2] - actual[0]
    actual_height = actual[3] - actual[1]

    return {
        "expected_bbox": expected,
        "actual_bbox": actual,
        "coordinate_error_avg": _average(coordinate_errors),
        "coordinate_error_max": max(coordinate_errors) if coordinate_errors else 0.0,
        "width_error": abs(expected_width - actual_width),
        "height_error": abs(expected_height - actual_height),
        "pass": max(coordinate_errors) <= BBOX_ERROR_LIMIT if coordinate_errors else True,
    }


def _polyline_count(geometry_result: Any) -> int:
    if hasattr(geometry_result, "polylines"):
        return len(getattr(geometry_result, "polylines"))
    metadata = getattr(geometry_result, "metadata", {}) or {}
    return int(metadata.get("polyline_count", 0))


def primitive_ratio(geometry_result: Any) -> dict[str, Any]:
    """Return primitive and polyline ratios for a GeometryResult."""
    circle_count = len(getattr(geometry_result, "circles", []))
    line_count = len(getattr(geometry_result, "lines", []))
    arc_count = len(getattr(geometry_result, "arcs", []))
    polyline_count = _polyline_count(geometry_result)
    primitive_count = circle_count + line_count + arc_count
    total_count = primitive_count + polyline_count

    def percent(count: int) -> float:
        return float((count / total_count) * 100.0) if total_count else 0.0

    return {
        "circle_percent": percent(circle_count),
        "line_percent": percent(line_count),
        "arc_percent": percent(arc_count),
        "polyline_percent": percent(polyline_count),
        "primitive_ratio": float(primitive_count / total_count) if total_count else 0.0,
        "primitive_percent": percent(primitive_count),
        "counts": {
            "circle": circle_count,
            "line": line_count,
            "arc": arc_count,
            "polyline": polyline_count,
            "primitive": primitive_count,
            "total": total_count,
        },
    }


def overall_score(expected_geometry: Any, actual_geometry: Any) -> dict[str, Any]:
    """Summarize accuracy, primitive ratio, and bounding-box comparison."""
    circle_comparison = compare_circles(expected_geometry.circles, actual_geometry.circles)
    line_comparison = compare_lines(expected_geometry.lines, actual_geometry.lines)
    bbox_comparison = compare_bbox(expected_geometry, actual_geometry)
    expected_ratio = primitive_ratio(expected_geometry)
    actual_ratio = primitive_ratio(actual_geometry)

    circle_pass = (
        circle_comparison["missing"] == 0
        and circle_comparison["extra"] == 0
        and circle_comparison["center_error_max"] <= CENTER_ERROR_LIMIT
        and circle_comparison["radius_error_max"] <= RADIUS_ERROR_LIMIT
    )
    line_pass = (
        line_comparison["missing"] == 0
        and line_comparison["extra"] == 0
        and line_comparison["length_error_max"] <= LENGTH_ERROR_LIMIT
        and line_comparison["distance_error_max"] <= LINE_DISTANCE_LIMIT
    )
    primitive_ratio_pass = actual_ratio["primitive_ratio"] >= expected_ratio["primitive_ratio"]
    pass_overall = circle_pass and line_pass and bbox_comparison["pass"] and primitive_ratio_pass

    return {
        "status": "PASS" if pass_overall else "FAIL",
        "pass": pass_overall,
        "accuracy_pass": circle_pass and line_pass,
        "primitive_ratio_pass": primitive_ratio_pass,
        "bbox_pass": bbox_comparison["pass"],
        "circles": circle_comparison,
        "lines": line_comparison,
        "bbox": bbox_comparison,
        "expected_primitive_ratio": expected_ratio,
        "actual_primitive_ratio": actual_ratio,
    }
