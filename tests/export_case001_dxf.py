"""Export V21 case001 PASS circle fits to an experimental DXF."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = PROJECT_ROOT / "tests" / "case001"
CLEANED_IMAGE = CASE_DIR / "cleaned.png"
EXPECTED_JSON = CASE_DIR / "expected.json"
OUTPUT_DXF = CASE_DIR / "result_v21_circles.dxf"
RESIDUAL_PASS_THRESHOLD = 1.0

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from dxf.geometry_exporter import export_geometry_to_dxf  # noqa: E402
from geometry.circle_detector import fit_circle_ransac  # noqa: E402
from geometry.contour_analyzer import classify_contour  # noqa: E402
from geometry.geometry_result import GeometryResult  # noqa: E402
from geometry.scale import compute_scale, transform_geometry_result  # noqa: E402


def _load_grayscale(path: Path) -> np.ndarray:
    if not path.is_file():
        raise FileNotFoundError(f"Required cleaned image not found: {path}")
    image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"Cannot read image: {path}")
    return image


def _to_binary(gray: np.ndarray) -> np.ndarray:
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    border_pixels = np.concatenate((binary[0, :], binary[-1, :], binary[:, 0], binary[:, -1]))
    if float(np.mean(border_pixels)) > 127.0:
        binary = cv2.bitwise_not(binary)
    return binary


def _find_contours(binary: np.ndarray) -> list[np.ndarray]:
    contours, _ = cv2.findContours(binary, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    return contours


def _contour_to_points(contour: np.ndarray) -> np.ndarray:
    return contour.reshape(-1, 2).astype(float)


def _circle_status(residual: float) -> str:
    return "PASS" if residual <= RESIDUAL_PASS_THRESHOLD else "FAIL"


def _load_expected() -> dict:
    if not EXPECTED_JSON.is_file():
        return {}
    with EXPECTED_JSON.open("r", encoding="utf-8") as file:
        return json.load(file)


def _marker_point(marker: dict) -> tuple[float, float] | None:
    if "cx" in marker and "cy" in marker:
        return float(marker["cx"]), float(marker["cy"])
    if "x" in marker and "y" in marker:
        return float(marker["x"]), float(marker["y"])
    if "center" in marker and len(marker["center"]) == 2:
        return float(marker["center"][0]), float(marker["center"][1])
    return None


def _scale_from_expected(expected: dict):
    scale_info = expected.get("scale", {})
    markers = scale_info.get("markers", [])
    marker_distance_mm = scale_info.get("marker_distance_mm") or scale_info.get("distance_mm")
    if marker_distance_mm is None or len(markers) < 2:
        return None

    marker1 = _marker_point(markers[0])
    marker2 = _marker_point(markers[1])
    if marker1 is None or marker2 is None:
        return None

    return compute_scale(marker1, marker2, marker_distance_mm)


def build_geometry_result() -> GeometryResult:
    """Build pixel-based GeometryResult from case001 cleaned image."""
    gray = _load_grayscale(CLEANED_IMAGE)
    binary = _to_binary(gray)
    contours = _find_contours(binary)
    result = GeometryResult(
        image_width=int(gray.shape[1]),
        image_height=int(gray.shape[0]),
        metadata={
            "case_id": "case001",
            "source_image": str(CLEANED_IMAGE),
            "contours_found": len(contours),
            "residual_pass_threshold": RESIDUAL_PASS_THRESHOLD,
        },
    )

    for contour in contours:
        points = _contour_to_points(contour)
        if classify_contour(points) != "circle_candidate":
            continue

        try:
            cx, cy, radius, residual, inlier_ratio = fit_circle_ransac(points)
        except ValueError:
            continue

        status = _circle_status(residual)
        if status != "PASS":
            continue
        result.add_circle(cx, cy, radius, residual, inlier_ratio, status)

    return result


def main() -> int:
    try:
        geometry = build_geometry_result()
        expected = _load_expected()
        scale = _scale_from_expected(expected)
        unit_mode = "pixel"

        if scale is not None:
            geometry_to_export = transform_geometry_result(geometry, scale)
            unit_mode = "mm"
        else:
            geometry_to_export = geometry
            print("WARNING: exporting in pixel units because marker scale is missing")

        output_path = export_geometry_to_dxf(geometry_to_export, OUTPUT_DXF)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1

    print("case001 V21 circle DXF export")
    print(f"image size: {geometry.image_width} x {geometry.image_height}")
    print(f"circle PASS count: {len(geometry_to_export.circles)}")
    print(f"output path: {output_path}")
    print(f"unit mode: {unit_mode}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
