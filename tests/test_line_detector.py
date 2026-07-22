"""Smoke tests for geometry.line_detector."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from geometry.line_detector import (  # noqa: E402
    fit_line_least_squares,
    is_line_candidate,
    split_polyline_to_lines,
)


def _assert(condition, message):
    if not condition:
        raise AssertionError(message)


def _horizontal_line():
    x = np.linspace(0.0, 100.0, 50)
    y = np.full_like(x, 10.0)
    return np.column_stack((x, y))


def _slanted_line():
    x = np.linspace(0.0, 120.0, 60)
    y = 0.5 * x + 7.0
    return np.column_stack((x, y))


def _noisy_line():
    x = np.linspace(0.0, 100.0, 80)
    y = 0.25 * x + 3.0 + 0.35 * np.sin(np.linspace(0.0, 8.0 * np.pi, 80))
    return np.column_stack((x, y))


def _arc_points():
    angles = np.linspace(0.0, np.pi / 2.0, 80)
    return np.column_stack((50.0 * np.cos(angles), 50.0 * np.sin(angles)))


def test_horizontal_line():
    points = _horizontal_line()
    fit = fit_line_least_squares(points)
    _assert(fit["residual_rms"] < 1e-9, "horizontal residual should be near zero")
    _assert(fit["max_deviation"] < 1e-9, "horizontal max deviation should be near zero")
    _assert(is_line_candidate(points), "horizontal line should be a candidate")


def test_slanted_line():
    points = _slanted_line()
    fit = fit_line_least_squares(points)
    _assert(fit["residual_rms"] < 1e-9, "slanted residual should be near zero")
    _assert(fit["length"] > 100.0, "slanted line should have meaningful length")
    _assert(is_line_candidate(points), "slanted line should be a candidate")


def test_noisy_line():
    points = _noisy_line()
    fit = fit_line_least_squares(points)
    _assert(fit["residual_rms"] < 0.5, "noisy line RMS should stay small")
    _assert(fit["max_deviation"] < 1.0, "noisy line max deviation should stay small")
    _assert(is_line_candidate(points), "lightly noisy line should be a candidate")


def test_arc_is_not_line():
    points = _arc_points()
    _assert(not is_line_candidate(points), "arc must not be accepted as a line")


def test_split_polyline_to_lines():
    first = np.column_stack((np.linspace(0.0, 50.0, 25), np.zeros(25)))
    second = np.column_stack((np.full(25, 50.0), np.linspace(0.0, 50.0, 25)))
    points = np.vstack((first, second[1:]))
    lines = split_polyline_to_lines(points, tolerance=1.0, min_length=20.0)
    _assert(len(lines) == 2, f"expected 2 line segments, got {len(lines)}")


def main():
    test_horizontal_line()
    test_slanted_line()
    test_noisy_line()
    test_arc_is_not_line()
    test_split_polyline_to_lines()
    print("PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
