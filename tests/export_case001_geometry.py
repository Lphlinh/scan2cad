"""Export case001 detected geometry into an in-memory GeometryResult."""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = PROJECT_ROOT / "tests" / "case001"
CLEANED_IMAGE = CASE_DIR / "cleaned.png"
RESIDUAL_PASS_THRESHOLD = 1.0

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from geometry.circle_detector import fit_circle_ransac  # noqa: E402
from geometry.contour_analyzer import classify_contour  # noqa: E402
from geometry.geometry_result import GeometryResult  # noqa: E402


def _load_grayscale(path: Path) -> np.ndarray:
    if not path.is_file():
        raise FileNotFoundError(f"Required cleaned image not found: {path}")

    image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if image is None:
        raise ValueError(f"Cannot read image: {path}")
    return image


def _to_binary(gray: np.ndarray) -> np.ndarray:
    _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    border_pixels = np.concatenate(
        (
            binary[0, :],
            binary[-1, :],
            binary[:, 0],
            binary[:, -1],
        )
    )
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


def build_geometry_result() -> GeometryResult:
    """Build a GeometryResult from case001 cleaned image."""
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


def print_summary(result: GeometryResult) -> None:
    """Print a compact geometry summary."""
    summary = result.summary()
    print("Geometry Summary")
    print("")
    print("Image:")
    print(f"{summary['image_width']} x {summary['image_height']}")
    print("")
    print(f"Circles PASS: {summary['pass_circles']}")
    print(f"Lines: {summary['line_count']}")
    print(f"Arcs: {summary['arc_count']}")
    print(f"Residual trung binh: {summary['average_residual']:.6f}")
    print(f"Residual lon nhat: {summary['max_residual']:.6f}")


def main() -> int:
    try:
        result = build_geometry_result()
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1

    print_summary(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
