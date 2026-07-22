"""Manual smoke test for geometry.scale."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from geometry.geometry_result import GeometryResult  # noqa: E402
from geometry.scale import compute_scale, transform_geometry_result  # noqa: E402


def _assert_close(actual: float, expected: float, name: str, tolerance: float = 1e-9) -> None:
    if abs(actual - expected) > tolerance:
        raise AssertionError(f"{name}: expected {expected}, got {actual}")


def main() -> int:
    scale = compute_scale(
        marker1_pixel=(100, 100),
        marker2_pixel=(300, 100),
        marker_distance_mm=100,
    )

    _assert_close(scale.pixel_distance, 200.0, "pixel_distance")
    _assert_close(scale.mm_per_pixel, 0.5, "mm_per_pixel")

    geometry = GeometryResult(image_width=500, image_height=400, metadata={"case_id": "scale_test"})
    geometry.add_circle(
        cx=200,
        cy=150,
        radius=20,
        residual=0.4,
        inlier_ratio=1.0,
        status="PASS",
    )
    geometry.add_line(x1=100, y1=100, x2=300, y2=100)
    geometry.add_arc(cx=250, cy=200, radius=50, start_angle=0, end_angle=90)

    scaled = transform_geometry_result(geometry, scale)
    circle = scaled.circles[0]
    line = scaled.lines[0]
    arc = scaled.arcs[0]

    _assert_close(circle.cx, 100.0, "circle.cx")
    _assert_close(circle.cy, 75.0, "circle.cy")
    _assert_close(circle.radius, 10.0, "circle.radius")
    _assert_close(circle.residual, 0.2, "circle.residual")
    _assert_close(line.x1, 50.0, "line.x1")
    _assert_close(line.y1, 50.0, "line.y1")
    _assert_close(line.x2, 150.0, "line.x2")
    _assert_close(line.y2, 50.0, "line.y2")
    _assert_close(arc.cx, 125.0, "arc.cx")
    _assert_close(arc.cy, 100.0, "arc.cy")
    _assert_close(arc.radius, 25.0, "arc.radius")

    if geometry.circles[0].cx != 200:
        raise AssertionError("original GeometryResult was modified")

    print("ScaleTransform")
    print(f"marker1_pixel: {scale.marker1_pixel}")
    print(f"marker2_pixel: {scale.marker2_pixel}")
    print(f"marker_distance_mm: {scale.marker_distance_mm}")
    print(f"pixel_distance: {scale.pixel_distance}")
    print(f"mm_per_pixel: {scale.mm_per_pixel}")
    print("")
    print("Circle pixel -> mm")
    print(f"center: ({geometry.circles[0].cx}, {geometry.circles[0].cy}) px -> ({circle.cx}, {circle.cy}) mm")
    print(f"radius: {geometry.circles[0].radius} px -> {circle.radius} mm")
    print("")
    print("PASS: scale transform test completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
