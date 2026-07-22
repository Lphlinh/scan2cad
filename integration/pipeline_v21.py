"""Integration layer for the V21 geometry pipeline.

This module does not call V20, GUI, file dialogs, message boxes, or Cloud Run.
It only connects existing V21 geometry modules behind a stable pipeline class.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from dxf.geometry_exporter import export_geometry_to_dxf
from geometry.circle_detector import fit_circle_ransac
from geometry.contour_analyzer import classify_contour
from geometry.geometry_result import GeometryResult
from geometry.line_detector import split_polyline_to_lines
from geometry.scale import ScaleTransform, transform_geometry_result


CIRCLE_RESIDUAL_PASS_THRESHOLD = 1.0
LINE_RMS_PASS_THRESHOLD = 1.0
LINE_MAX_DEVIATION_PASS_THRESHOLD = 2.0


def _as_points(contour: Any) -> np.ndarray:
    points = np.asarray(contour, dtype=float)
    if points.ndim == 3 and points.shape[1:] == (1, 2):
        points = points.reshape(-1, 2)
    if points.ndim != 2 or points.shape[1] != 2:
        raise ValueError("contour must be an Nx2 point array.")
    return points


class PipelineV21:
    """Thin integration layer for the future V21 geometry flow."""

    def __init__(self) -> None:
        self.cleaned_image = None
        self.contours: list[Any] | None = None
        self.circle_fits: list[dict[str, Any]] = []
        self.line_fits: list[dict[str, Any]] = []
        self.geometry_result: GeometryResult | None = None

    def load_cleaned_image(self, cleaned_image_path: str | Path) -> Any:
        """Load cleaned image after V20 or Cloud Run has produced it."""
        raise NotImplementedError(
            "Image loading is not implemented in Phase 2. "
            "A dedicated image_io module should provide this later."
        )

    def extract_contours(self, cleaned_image: Any | None = None) -> list[Any]:
        """Extract contours from a cleaned binary image."""
        raise NotImplementedError(
            "Contour extraction is not implemented in Phase 2. "
            "A dedicated contour extraction module should provide this later."
        )

    def detect_circles(self, contours: list[Any] | None = None) -> list[dict[str, Any]]:
        """Detect circle primitives by calling the V21 circle detector."""
        source_contours = contours if contours is not None else self.contours
        if source_contours is None:
            raise ValueError("contours are required before detect_circles().")

        circle_fits: list[dict[str, Any]] = []
        for contour_index, contour in enumerate(source_contours, start=1):
            points = _as_points(contour)
            if classify_contour(points) != "circle_candidate":
                continue

            cx, cy, radius, residual, inlier_ratio = fit_circle_ransac(points)
            status = "PASS" if residual <= CIRCLE_RESIDUAL_PASS_THRESHOLD else "FAIL"
            circle_fits.append(
                {
                    "contour_index": contour_index,
                    "cx": cx,
                    "cy": cy,
                    "radius": radius,
                    "residual": residual,
                    "inlier_ratio": inlier_ratio,
                    "status": status,
                }
            )

        self.circle_fits = circle_fits
        return circle_fits

    def detect_lines(self, contours: list[Any] | None = None) -> list[dict[str, Any]]:
        """Detect line primitives by calling the V21 line detector."""
        source_contours = contours if contours is not None else self.contours
        if source_contours is None:
            raise ValueError("contours are required before detect_lines().")

        line_fits: list[dict[str, Any]] = []
        for contour_index, contour in enumerate(source_contours, start=1):
            points = _as_points(contour)
            segments = split_polyline_to_lines(points, tolerance=2.0, min_length=20.0)
            for segment_index, segment in enumerate(segments, start=1):
                status = (
                    "PASS"
                    if segment["residual_rms"] <= LINE_RMS_PASS_THRESHOLD
                    and segment["max_deviation"] <= LINE_MAX_DEVIATION_PASS_THRESHOLD
                    else "FAIL"
                )
                line_fits.append(
                    {
                        "contour_index": contour_index,
                        "segment_index": segment_index,
                        "start": segment.get("start"),
                        "end": segment.get("end"),
                        "length": segment["length"],
                        "residual_rms": segment["residual_rms"],
                        "max_deviation": segment["max_deviation"],
                        "status": status,
                    }
                )

        self.line_fits = line_fits
        return line_fits

    def build_geometry(
        self,
        image_width: int,
        image_height: int,
        circles: list[dict[str, Any]] | None = None,
        lines: list[dict[str, Any]] | None = None,
    ) -> GeometryResult:
        """Build a GeometryResult from detected primitives."""
        geometry = GeometryResult(
            image_width=int(image_width),
            image_height=int(image_height),
            metadata={"source": "PipelineV21", "unit": "pixel"},
        )

        for circle in circles if circles is not None else self.circle_fits:
            geometry.add_circle(
                circle["cx"],
                circle["cy"],
                circle["radius"],
                circle["residual"],
                circle["inlier_ratio"],
                circle["status"],
            )

        for line in lines if lines is not None else self.line_fits:
            if line["status"] != "PASS" or line["start"] is None or line["end"] is None:
                continue
            x1, y1 = line["start"]
            x2, y2 = line["end"]
            geometry.add_line(x1, y1, x2, y2)

        self.geometry_result = geometry
        return geometry

    def apply_scale(
        self,
        scale: ScaleTransform,
        geometry_result: GeometryResult | None = None,
    ) -> GeometryResult:
        """Convert a GeometryResult from pixels to millimeters."""
        source_geometry = geometry_result if geometry_result is not None else self.geometry_result
        if source_geometry is None:
            raise ValueError("geometry_result is required before apply_scale().")

        scaled_geometry = transform_geometry_result(source_geometry, scale)
        self.geometry_result = scaled_geometry
        return scaled_geometry

    def export_dxf(
        self,
        output_path: str | Path,
        geometry_result: GeometryResult | None = None,
    ) -> Path:
        """Export the current GeometryResult through the V21 DXF exporter."""
        source_geometry = geometry_result if geometry_result is not None else self.geometry_result
        if source_geometry is None:
            raise ValueError("geometry_result is required before export_dxf().")

        return export_geometry_to_dxf(source_geometry, output_path)
