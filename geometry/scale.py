"""Pixel-to-millimeter scale transforms for geometry results."""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot, isfinite
from typing import Sequence

from geometry.geometry_result import ArcEntity, CircleEntity, GeometryResult, LineEntity


PointLike = Sequence[float]


@dataclass(frozen=True)
class ScaleTransform:
    """Uniform scale transform from pixel units to millimeters."""

    marker1_pixel: tuple[float, float]
    marker2_pixel: tuple[float, float]
    marker_distance_mm: float
    pixel_distance: float
    mm_per_pixel: float


def _point(point: PointLike, name: str) -> tuple[float, float]:
    if len(point) != 2:
        raise ValueError(f"{name} must contain exactly 2 values.")
    x = float(point[0])
    y = float(point[1])
    if not isfinite(x) or not isfinite(y):
        raise ValueError(f"{name} coordinates must be finite.")
    return x, y


def _positive_number(value: float, name: str) -> float:
    number = float(value)
    if not isfinite(number) or number <= 0.0:
        raise ValueError(f"{name} must be a positive finite number.")
    return number


def distance_pixel(p1: PointLike, p2: PointLike) -> float:
    """Return the Euclidean distance between two pixel points."""
    x1, y1 = _point(p1, "p1")
    x2, y2 = _point(p2, "p2")
    return float(hypot(x2 - x1, y2 - y1))


def compute_scale(
    marker1_pixel: PointLike,
    marker2_pixel: PointLike,
    marker_distance_mm: float,
) -> ScaleTransform:
    """Compute a uniform pixel-to-mm scale from two marker centers."""
    marker1 = _point(marker1_pixel, "marker1_pixel")
    marker2 = _point(marker2_pixel, "marker2_pixel")
    real_distance = _positive_number(marker_distance_mm, "marker_distance_mm")
    pixel_distance = distance_pixel(marker1, marker2)
    if pixel_distance <= 0.0:
        raise ValueError("marker pixel distance must be greater than 0.")

    return ScaleTransform(
        marker1_pixel=marker1,
        marker2_pixel=marker2,
        marker_distance_mm=real_distance,
        pixel_distance=pixel_distance,
        mm_per_pixel=real_distance / pixel_distance,
    )


def pixel_to_mm(x_pixel: float, y_pixel: float, scale: ScaleTransform) -> tuple[float, float]:
    """Convert a pixel coordinate to millimeters using uniform scale."""
    x = float(x_pixel)
    y = float(y_pixel)
    if not isfinite(x) or not isfinite(y):
        raise ValueError("pixel coordinates must be finite.")
    return x * scale.mm_per_pixel, y * scale.mm_per_pixel


def radius_to_mm(radius_pixel: float, scale: ScaleTransform) -> float:
    """Convert a pixel radius to millimeters using uniform scale."""
    radius = _positive_number(radius_pixel, "radius_pixel")
    return radius * scale.mm_per_pixel


def transform_geometry_result(
    geometry_result: GeometryResult,
    scale: ScaleTransform,
) -> GeometryResult:
    """Return a new GeometryResult with all primitives converted to mm."""
    scaled = GeometryResult(
        image_width=geometry_result.image_width,
        image_height=geometry_result.image_height,
        metadata={
            **dict(geometry_result.metadata),
            "unit": "mm",
            "scale": {
                "marker1_pixel": scale.marker1_pixel,
                "marker2_pixel": scale.marker2_pixel,
                "marker_distance_mm": scale.marker_distance_mm,
                "pixel_distance": scale.pixel_distance,
                "mm_per_pixel": scale.mm_per_pixel,
            },
        },
    )

    for circle in geometry_result.circles:
        cx, cy = pixel_to_mm(circle.cx, circle.cy, scale)
        scaled.circles.append(
            CircleEntity(
                cx=cx,
                cy=cy,
                radius=radius_to_mm(circle.radius, scale),
                residual=circle.residual * scale.mm_per_pixel,
                inlier_ratio=circle.inlier_ratio,
                status=circle.status,
            )
        )

    for line in geometry_result.lines:
        x1, y1 = pixel_to_mm(line.x1, line.y1, scale)
        x2, y2 = pixel_to_mm(line.x2, line.y2, scale)
        scaled.lines.append(LineEntity(x1=x1, y1=y1, x2=x2, y2=y2))

    for arc in geometry_result.arcs:
        cx, cy = pixel_to_mm(arc.cx, arc.cy, scale)
        scaled.arcs.append(
            ArcEntity(
                cx=cx,
                cy=cy,
                radius=radius_to_mm(arc.radius, scale),
                start_angle=arc.start_angle,
                end_angle=arc.end_angle,
            )
        )

    return scaled
