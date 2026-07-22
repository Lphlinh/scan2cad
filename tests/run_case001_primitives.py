"""Run primitive detection report for Golden Dataset case001."""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = PROJECT_ROOT / "tests" / "case001"
CLEANED_IMAGE = CASE_DIR / "cleaned.png"
CIRCLE_RESIDUAL_PASS_THRESHOLD = 1.0
LINE_RMS_PASS_THRESHOLD = 1.0
LINE_MAX_DEVIATION_PASS_THRESHOLD = 2.0
BEST_ARC_CENTER_DELTA_REVIEW_THRESHOLD = 5.0

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from geometry.circle_detector import fit_circle_best_arc, fit_circle_ransac  # noqa: E402
from geometry.contour_analyzer import classify_contour  # noqa: E402
from geometry.line_detector import fit_line_least_squares  # noqa: E402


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
    return "PASS" if residual <= CIRCLE_RESIDUAL_PASS_THRESHOLD else "FAIL"


def _center_delta(p1: tuple[float, float], p2: tuple[float, float]) -> float:
    return float(np.hypot(p1[0] - p2[0], p1[1] - p2[1]))


def _circle_recommendation(circle: dict) -> str:
    if "best_arc_error" in circle:
        return "USE_RANSAC" if circle["ransac_residual"] <= CIRCLE_RESIDUAL_PASS_THRESHOLD else "REVIEW"
    if circle["center_delta"] > BEST_ARC_CENTER_DELTA_REVIEW_THRESHOLD:
        return "REVIEW"
    if circle["ransac_residual"] <= CIRCLE_RESIDUAL_PASS_THRESHOLD:
        return "USE_RANSAC"
    if circle["best_arc_residual"] <= CIRCLE_RESIDUAL_PASS_THRESHOLD:
        return "USE_BEST_ARC"
    return "REVIEW"


def _line_status(residual_rms: float, max_deviation: float) -> str:
    if residual_rms <= LINE_RMS_PASS_THRESHOLD and max_deviation <= LINE_MAX_DEVIATION_PASS_THRESHOLD:
        return "PASS"
    return "FAIL"


def main() -> int:
    try:
        gray = _load_grayscale(CLEANED_IMAGE)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR: {exc}")
        return 1

    binary = _to_binary(gray)
    contours = _find_contours(binary)

    circle_candidates = 0
    circle_pass = 0
    circle_fail = 0
    line_candidates = 0
    line_pass = 0
    line_fail = 0
    line_results = []
    circle_compare_results = []

    for index, contour in enumerate(contours, start=1):
        points = _contour_to_points(contour)
        label = classify_contour(points)

        if label == "circle_candidate":
            circle_candidates += 1
            try:
                ransac_cx, ransac_cy, ransac_r, ransac_residual, ransac_inlier_ratio = fit_circle_ransac(points)
            except ValueError:
                circle_fail += 1
                continue

            circle_compare = {
                "contour_index": index,
                "ransac_cx": ransac_cx,
                "ransac_cy": ransac_cy,
                "ransac_r": ransac_r,
                "ransac_residual": ransac_residual,
                "ransac_inlier_ratio": ransac_inlier_ratio,
            }
            try:
                arc_cx, arc_cy, arc_r, arc_residual, arc_inlier_ratio, arc_point_count = fit_circle_best_arc(points)
                circle_compare.update(
                    {
                        "best_arc_cx": arc_cx,
                        "best_arc_cy": arc_cy,
                        "best_arc_r": arc_r,
                        "best_arc_residual": arc_residual,
                        "best_arc_inlier_ratio": arc_inlier_ratio,
                        "best_arc_point_count": arc_point_count,
                        "center_delta": _center_delta((ransac_cx, ransac_cy), (arc_cx, arc_cy)),
                    }
                )
            except ValueError as exc:
                circle_compare["best_arc_error"] = str(exc)
            circle_compare["recommendation"] = _circle_recommendation(circle_compare)
            circle_compare_results.append(circle_compare)

            if _circle_status(ransac_residual) == "PASS":
                circle_pass += 1
            else:
                circle_fail += 1

        if label == "line_candidate":
            line_candidates += 1
            try:
                fit = fit_line_least_squares(points)
                status = _line_status(fit["residual_rms"], fit["max_deviation"])
            except ValueError:
                fit = {
                    "length": 0.0,
                    "residual_rms": float("inf"),
                    "max_deviation": float("inf"),
                }
                status = "FAIL"

            if status == "PASS":
                line_pass += 1
            else:
                line_fail += 1

            line_results.append(
                {
                    "contour_index": index,
                    "length": fit["length"],
                    "residual_rms": fit["residual_rms"],
                    "max_deviation": fit["max_deviation"],
                    "status": status,
                }
            )

    print("Scan2CAD case001 primitive report")
    print(f"image size: {gray.shape[1]} x {gray.shape[0]}")
    print(f"total contours: {len(contours)}")
    print(f"circle candidates: {circle_candidates}")
    print(f"circle PASS: {circle_pass}")
    print(f"circle FAIL: {circle_fail}")
    print(f"line candidates: {line_candidates}")
    print(f"line PASS: {line_pass}")
    print(f"line FAIL: {line_fail}")

    print("")
    print("circle fit comparison: ransac vs best_arc")
    if not circle_compare_results:
        print("none")
    for circle in circle_compare_results:
        if "best_arc_error" in circle:
            print(
                "circle: "
                f"contour_index={circle['contour_index']}, "
                f"ransac_cx={circle['ransac_cx']:.3f}, "
                f"ransac_cy={circle['ransac_cy']:.3f}, "
                f"ransac_r={circle['ransac_r']:.3f}, "
                f"ransac_residual={circle['ransac_residual']:.6f}, "
                f"best_arc_error={circle['best_arc_error']}, "
                f"recommendation={circle['recommendation']}"
            )
            continue
        print(
            "circle: "
            f"contour_index={circle['contour_index']}, "
            f"ransac_cx={circle['ransac_cx']:.3f}, "
            f"ransac_cy={circle['ransac_cy']:.3f}, "
            f"ransac_r={circle['ransac_r']:.3f}, "
            f"ransac_residual={circle['ransac_residual']:.6f}, "
            f"best_arc_cx={circle['best_arc_cx']:.3f}, "
            f"best_arc_cy={circle['best_arc_cy']:.3f}, "
            f"best_arc_r={circle['best_arc_r']:.3f}, "
            f"best_arc_residual={circle['best_arc_residual']:.6f}, "
            f"center_delta={circle['center_delta']:.6f}, "
            f"arc_point_count={circle['best_arc_point_count']}, "
            f"recommendation={circle['recommendation']}"
        )

    recommendation_counts = {"USE_RANSAC": 0, "USE_BEST_ARC": 0, "REVIEW": 0}
    for circle in circle_compare_results:
        recommendation_counts[circle["recommendation"]] += 1
    print("")
    print("circle fit recommendation summary")
    print(f"USE_RANSAC: {recommendation_counts['USE_RANSAC']}")
    print(f"USE_BEST_ARC: {recommendation_counts['USE_BEST_ARC']}")
    print(f"REVIEW: {recommendation_counts['REVIEW']}")

    if line_results:
        print("")
        print("line fits:")
        for line in line_results:
            print(
                "line: "
                f"contour_index={line['contour_index']}, "
                f"length={line['length']:.3f}, "
                f"residual_rms={line['residual_rms']:.6f}, "
                f"max_deviation={line['max_deviation']:.6f}, "
                f"status={line['status']}"
            )
    else:
        print("")
        print("line fits: none")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())