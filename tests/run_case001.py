"""Run a simple contour/circle report for Golden Dataset case001."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = PROJECT_ROOT / "tests" / "case001"
INPUT_IMAGE = CASE_DIR / "input.jpg"
CLEANED_IMAGE = CASE_DIR / "cleaned.png"
RESIDUAL_PASS_THRESHOLD = 1.0

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from geometry.circle_detector import fit_circle_ransac  # noqa: E402
from geometry.contour_analyzer import debug_contour_features  # noqa: E402


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a contour/circle report for Golden Dataset case001."
    )
    parser.add_argument(
        "--raw",
        action="store_true",
        help="fallback to tests/case001/input.jpg when cleaned.png is not available",
    )
    return parser.parse_args()


def _select_image_path(use_raw: bool) -> tuple[Path | None, str]:
    if CLEANED_IMAGE.is_file():
        return CLEANED_IMAGE, "cleaned"
    if use_raw:
        return INPUT_IMAGE, "raw"
    return None, "missing_cleaned"


def _load_grayscale(path: Path) -> np.ndarray:
    if not path.is_file():
        raise FileNotFoundError(f"Input image not found: {path}")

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


def _contour_to_points(contour: np.ndarray) -> np.ndarray:
    return contour.reshape(-1, 2).astype(float)


def _find_contours(binary: np.ndarray) -> list[np.ndarray]:
    contours, _ = cv2.findContours(binary, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    return contours


def _shape_balance(width: float, height: float) -> float:
    if width <= 0.0 or height <= 0.0:
        return math.inf
    return float(max(width, height) / min(width, height))


def _is_relaxed_circle_probe_candidate(features: dict) -> bool:
    return (
        features["point_count"] >= 20
        and features["circularity"] >= 0.45
        and _shape_balance(features["width"], features["height"]) <= 2.0
    )


def _print_top_contours(contour_debug: list[dict], limit: int = 15) -> None:
    print(f"top_contours_by_area: {min(limit, len(contour_debug))}")
    print(
        "idx    label              pts      area     perimeter  circularity  "
        "width    height   aspect    closed"
    )
    for item in sorted(contour_debug, key=lambda row: row["features"]["area"], reverse=True)[:limit]:
        features = item["features"]
        print(
            f"{item['index']:>4}  "
            f"{features['classify_label']:<17}  "
            f"{features['point_count']:>5}  "
            f"{features['area']:>9.2f}  "
            f"{features['perimeter']:>10.2f}  "
            f"{features['circularity']:>11.3f}  "
            f"{features['width']:>7.2f}  "
            f"{features['height']:>7.2f}  "
            f"{features['aspect_ratio']:>7.3f}  "
            f"{str(features['is_closed']):>6}"
        )


def _fit_circle(points: np.ndarray):
    return fit_circle_ransac(points)


def _circle_status(residual: float) -> str:
    return "PASS" if residual <= RESIDUAL_PASS_THRESHOLD else "FAIL"


def _print_circle_results(title: str, results: list[tuple[int, float, float, float, float, float]]) -> tuple[int, int]:
    print(title)
    pass_count = 0
    fail_count = 0
    for result_index, (contour_index, cx, cy, radius, residual, inlier_ratio) in enumerate(results, start=1):
        status = _circle_status(residual)
        if status == "PASS":
            pass_count += 1
        else:
            fail_count += 1
        print(
            "circle "
            f"{result_index}: contour_index={contour_index}, "
            f"cx={cx:.3f}, cy={cy:.3f}, r={radius:.3f}, "
            f"residual={residual:.6f}, inlier_ratio={inlier_ratio:.3f}, "
            f"status={status}"
        )
    return pass_count, fail_count


def main() -> int:
    args = _parse_args()
    image_path, source_mode = _select_image_path(args.raw)
    if image_path is None:
        print("ERROR: tests/case001/cleaned.png was not found.")
        print("Geometry Engine must run on the AI-cleaned image, not the raw photo.")
        print("Run V20 or Cloud Run first to create tests/case001/cleaned.png.")
        print("For a raw-image debug fallback only, run: python -B tests/run_case001.py --raw")
        return 1

    gray = _load_grayscale(image_path)
    binary = _to_binary(gray)
    contours = _find_contours(binary)

    print("Scan2CAD case001 contour report")
    print(f"source_mode: {source_mode}")
    print(f"input: {image_path}")
    print(f"image_size: width={gray.shape[1]}, height={gray.shape[0]}")
    print(f"contours_found: {len(contours)}")

    contour_debug = []
    for index, contour in enumerate(contours, start=1):
        points = _contour_to_points(contour)
        features = debug_contour_features(points)
        contour_debug.append({"index": index, "points": points, "features": features})

    _print_top_contours(contour_debug)

    circle_results = []
    for item in contour_debug:
        if item["features"]["classify_label"] != "circle_candidate":
            continue

        try:
            cx, cy, radius, residual, inlier_ratio = _fit_circle(item["points"])
        except ValueError as exc:
            print(f"circle_candidate #{item['index']}: fit_failed={exc}")
            continue

        circle_results.append((item["index"], cx, cy, radius, residual, inlier_ratio))

    print(f"circle_candidates: {len(circle_results)}")

    if circle_results:
        pass_count, fail_count = _print_circle_results("official circle_candidate fits:", circle_results)
        print(f"total_circle_candidates: {len(circle_results)}")
        print(f"pass_circles: {pass_count}")
        print(f"fail_circles: {fail_count}")
        return 0

    print("WARNING: no circle_candidate contours were found.")
    print("relaxed circle probe: diagnostic only, not official circle detection result")

    relaxed_results = []
    for item in contour_debug:
        if not _is_relaxed_circle_probe_candidate(item["features"]):
            continue

        try:
            cx, cy, radius, residual, inlier_ratio = _fit_circle(item["points"])
        except ValueError as exc:
            print(f"relaxed_probe #{item['index']}: fit_failed={exc}")
            continue

        relaxed_results.append((item["index"], cx, cy, radius, residual, inlier_ratio))

    if not relaxed_results:
        print("relaxed circle probe: no contours matched relaxed criteria.")
        return 0

    _print_circle_results("relaxed circle probe fits:", relaxed_results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())