"""Intermediate geometry result objects before DXF export."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class CircleEntity:
    """Circle primitive detected by the geometry engine."""

    cx: float
    cy: float
    radius: float
    residual: float
    inlier_ratio: float
    status: str


@dataclass
class LineEntity:
    """Line primitive detected by the geometry engine."""

    x1: float
    y1: float
    x2: float
    y2: float


@dataclass
class ArcEntity:
    """Arc primitive detected by the geometry engine."""

    cx: float
    cy: float
    radius: float
    start_angle: float
    end_angle: float


@dataclass
class GeometryResult:
    """Container for geometry primitives before DXF export."""

    image_width: int
    image_height: int
    circles: list[CircleEntity] = field(default_factory=list)
    lines: list[LineEntity] = field(default_factory=list)
    arcs: list[ArcEntity] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def add_circle(
        self,
        cx: float,
        cy: float,
        radius: float,
        residual: float,
        inlier_ratio: float,
        status: str,
    ) -> CircleEntity:
        """Add a circle primitive."""
        circle = CircleEntity(
            cx=float(cx),
            cy=float(cy),
            radius=float(radius),
            residual=float(residual),
            inlier_ratio=float(inlier_ratio),
            status=str(status),
        )
        self.circles.append(circle)
        return circle

    def add_line(self, x1: float, y1: float, x2: float, y2: float) -> LineEntity:
        """Add a line primitive."""
        line = LineEntity(float(x1), float(y1), float(x2), float(y2))
        self.lines.append(line)
        return line

    def add_arc(
        self,
        cx: float,
        cy: float,
        radius: float,
        start_angle: float,
        end_angle: float,
    ) -> ArcEntity:
        """Add an arc primitive."""
        arc = ArcEntity(
            float(cx),
            float(cy),
            float(radius),
            float(start_angle),
            float(end_angle),
        )
        self.arcs.append(arc)
        return arc

    def summary(self) -> dict[str, Any]:
        """Return aggregate counts and residual metrics."""
        pass_circles = [circle for circle in self.circles if circle.status == "PASS"]
        residuals = [circle.residual for circle in pass_circles]
        average_residual = sum(residuals) / len(residuals) if residuals else 0.0
        max_residual = max(residuals) if residuals else 0.0

        return {
            "image_width": self.image_width,
            "image_height": self.image_height,
            "circle_count": len(self.circles),
            "pass_circles": len(pass_circles),
            "line_count": len(self.lines),
            "arc_count": len(self.arcs),
            "average_residual": average_residual,
            "max_residual": max_residual,
            "metadata": dict(self.metadata),
        }
