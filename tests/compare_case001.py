"""Demo comparison for Geometry Compare Engine using in-memory models."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from compare.geometry_compare import (  # noqa: E402
    compare_bbox,
    compare_circles,
    compare_lines,
    overall_score,
    primitive_ratio,
)
from geometry.geometry_result import GeometryResult  # noqa: E402


def _build_expected_geometry() -> GeometryResult:
    geometry = GeometryResult(300, 200, metadata={"name": "A", "polyline_count": 4})
    geometry.add_circle(100.0, 100.0, 20.0, 0.2, 0.98, "PASS")
    geometry.add_circle(180.0, 80.0, 15.0, 0.3, 0.97, "PASS")
    geometry.add_line(0.0, 0.0, 100.0, 0.0)
    return geometry


def _build_actual_geometry() -> GeometryResult:
    geometry = GeometryResult(300, 200, metadata={"name": "B", "polyline_count": 2})
    geometry.add_circle(100.1, 100.1, 20.4, 0.4, 0.96, "PASS")
    geometry.add_circle(179.9, 80.0, 14.8, 0.5, 0.95, "PASS")
    geometry.add_line(0.0, 0.1, 100.0, 0.0)
    return geometry


def main() -> int:
    expected = _build_expected_geometry()
    actual = _build_actual_geometry()

    circle_report = compare_circles(expected.circles, actual.circles)
    line_report = compare_lines(expected.lines, actual.lines)
    bbox_report = compare_bbox(expected, actual)
    expected_ratio = primitive_ratio(expected)
    actual_ratio = primitive_ratio(actual)
    score = overall_score(expected, actual)

    print("Geometry Compare case001 demo")
    print(f"circle matched: {circle_report['matched']}")
    print(f"circle missing: {circle_report['missing']}")
    print(f"circle extra: {circle_report['extra']}")
    print(f"center_error_avg: {circle_report['center_error_avg']:.6f}")
    print(f"center_error_max: {circle_report['center_error_max']:.6f}")
    print(f"radius_error_avg: {circle_report['radius_error_avg']:.6f}")
    print(f"radius_error_max: {circle_report['radius_error_max']:.6f}")
    print(f"line matched: {line_report['matched']}")
    print(f"line length_error_max: {line_report['length_error_max']:.6f}")
    print(f"line angle_error_max: {line_report['angle_error_max']:.6f}")
    print(f"line distance_error_max: {line_report['distance_error_max']:.6f}")
    print(f"bbox pass: {bbox_report['pass']}")
    print(f"bbox coordinate_error_max: {bbox_report['coordinate_error_max']:.6f}")
    print(f"expected primitive ratio: {expected_ratio['primitive_percent']:.2f}%")
    print(f"actual primitive ratio: {actual_ratio['primitive_percent']:.2f}%")
    print(f"overall status: {score['status']}")

    return 0 if score["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
