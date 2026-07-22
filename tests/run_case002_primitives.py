"""Run primitive detection report for Golden Dataset case002."""

from __future__ import annotations

import sys
from pathlib import Path

import cv2
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CASE_DIR = PROJECT_ROOT / "tests" / "case002"
CLEANED_IMAGE = CASE_DIR / "cleaned.png"
CIRCLE_RESIDUAL_PASS_THRESHOLD = 1.0
LINE_RMS_PASS_THRESHOLD = 1.0
LINE_MAX_DEVIATION_PASS_THRESHOLD = 2.0

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from geometry.circle_detector import fit_circle_ransac  # noqa: E402
from geometry.contour_analyzer import classify_contour, debug_contour_features  # noqa: E402
from geometry.line_detector import fit_line_least_squares, split_polyline_to_lines  # noqa: E402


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


def _line_status(residual_rms: float, max_deviation: float) -> str:
    if residual_rms <= LINE_RMS_PASS_THRESHOLD and max_deviation <= LINE_MAX_DEVIATION_PASS_THRESHOLD:
        return "PASS"
    return "FAIL"


def _print_top_contours(contour_debug: list[dict], limit: int = 15) -> None:
    print("")
    print(f"top contours by area: {min(limit, len(contour_debug))}")
    print(
        "idx    label              pts      area     perimeter  width    height   "
        "aspect    circularity  closed"
    )
    for item in sorted(contour_debug, key=lambda row: row["features"]["area"], reverse=True)[:limit]:
        features = item["features"]
        print(
            f"{item['index']:>4}  "
            f"{features['classify_label']:<17}  "
            f"{features['point_count']:>5}  "
            f"{features['area']:>9.2f}  "
            f"{features['perimeter']:>10.2f}  "
            f"{features['width']:>7.2f}  "
            f"{features['height']:>7.2f}  "
            f"{features['aspect_ratio']:>7.3f}  "
            f"{features['circularity']:>11.3f}  "
            f"{str(features['is_closed']):>6}"
        )


def _fit_line_result(points: np.ndarray) -> dict:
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
    return {
        "length": fit["length"],
        "residual_rms": fit["residual_rms"],
        "max_deviation": fit["max_deviation"],
        "status": status,
    }


def _print_line_results(title: str, line_results: list[dict]) -> None:
    print("")
    print(title)
    if not line_results:
        print("none")
        return
    for line in line_results:
        print(
            "line: "
            f"contour_index={line['contour_index']}, "
            f"length={line['length']:.3f}, "
            f"residual_rms={line['residual_rms']:.6f}, "
            f"max_deviation={line['max_deviation']:.6f}, "
            f"status={line['status']}"
        )


def _segment_line_probe(contour_debug: list[dict]) -> list[dict]:
    segment_results = []
    for item in contour_debug:
        if item["features"]["point_count"] < 20:
            continue

        try:
            segments = split_polyline_to_lines(item["points"], tolerance=2.0, min_length=20.0)
        except ValueError:
            continue

        for segment_index, segment in enumerate(segments, start=1):
            status = _line_status(segment["residual_rms"], segment["max_deviation"])
            segment_results.append(
                {
                    "contour_index": item["index"],
                    "segment_index": segment_index,
                    "length": segment["length"],
                    "residual_rms": segment["residual_rms"],
                    "max_deviation": segment["max_deviation"],
                    "status": status,
                }
            )
    return segment_results


def _print_segment_line_probe(segment_results: list[dict]) -> None:
    print("")
    print("segmented line probe: diagnostic only, not official line detection result")
    print("segmented line probe fits:")
    if not segment_results:
        print("none")
    else:
        for segment in segment_results:
            print(
                "segment_line: "
                f"contour_index={segment['contour_index']}, "
                f"segment_index={segment['segment_index']}, "
                f"length={segment['length']:.3f}, "
                f"residual_rms={segment['residual_rms']:.6f}, "
                f"max_deviation={segment['max_deviation']:.6f}, "
                f"status={segment['status']}"
            )

    pass_count = sum(1 for segment in segment_results if segment["status"] == "PASS")
    fail_count = sum(1 for segment in segment_results if segment["status"] == "FAIL")
    print(f"segment_lines_found: {len(segment_results)}")
    print(f"segment_line_PASS: {pass_count}")
    print(f"segment_line_FAIL: {fail_count}")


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
    contour_debug = []

    for index, contour in enumerate(contours, start=1):
        points = _contour_to_points(contour)
        features = debug_contour_features(points)
        label = features["classify_label"]
        contour_debug.append({"index": index, "points": points, "features": features})

        if label == "circle_candidate":
            circle_candidates += 1
            try:
                _, _, _, residual, _ = fit_circle_ransac(points)
            except ValueError:
                circle_fail += 1
                continue
            if _circle_status(residual) == "PASS":
                circle_pass += 1
            else:
                circle_fail += 1

        if label == "line_candidate":
            line_candidates += 1
            line = _fit_line_result(points)
            line["contour_index"] = index

            if line["status"] == "PASS":
                line_pass += 1
            else:
                line_fail += 1

            line_results.append(line)

    print("Scan2CAD case002 primitive report")
    print(f"image size: {gray.shape[1]} x {gray.shape[0]}")
    print(f"total contours: {len(contours)}")
    print(f"circle candidates: {circle_candidates}")
    print(f"circle PASS: {circle_pass}")
    print(f"circle FAIL: {circle_fail}")
    print(f"line candidates: {line_candidates}")
    print(f"line PASS: {line_pass}")
    print(f"line FAIL: {line_fail}")

    _print_top_contours(contour_debug)
    _print_line_results("line fits:", line_results)

    if line_candidates == 0:
        segment_results = _segment_line_probe(contour_debug)
        _print_segment_line_probe(segment_results)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())