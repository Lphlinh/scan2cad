"""Smoke tests for best-arc circle fitting."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from geometry.circle_detector import fit_circle_best_arc, fit_circle_taubin  # noqa: E402


def _circle_points(cx, cy, radius, count=360):
    angles = np.linspace(0.0, 2.0 * math.pi, count, endpoint=False)
    return np.column_stack((cx + radius * np.cos(angles), cy + radius * np.sin(angles)))


def _center_error(fit, expected_center):
    return float(math.hypot(fit[0] - expected_center[0], fit[1] - expected_center[1]))


def test_clean_circle():
    points = _circle_points(12.0, -7.0, 35.0)
    fit = fit_circle_best_arc(points)
    assert _center_error(fit, (12.0, -7.0)) <= 0.05
    assert abs(fit[2] - 35.0) <= 0.05
    assert fit[3] <= 0.05
    assert fit[5] >= 40


def test_deformed_arc_is_better_than_whole_contour_fit():
    points = _circle_points(0.0, 0.0, 50.0)
    angles = np.arctan2(points[:, 1], points[:, 0])
    deformed = (angles > -0.2) & (angles < 2.4)
    points[deformed] *= 0.96

    whole_fit = fit_circle_taubin(points)
    best_arc_fit = fit_circle_best_arc(points)

    assert _center_error(best_arc_fit, (0.0, 0.0)) < _center_error(whole_fit, (0.0, 0.0))
    assert best_arc_fit[3] <= 1.0


def test_outliers_are_ignored():
    points = _circle_points(25.0, 40.0, 30.0)
    rng = np.random.default_rng(42)
    outliers = rng.uniform(-120.0, 140.0, size=(40, 2))
    noisy_points = np.vstack((points, outliers))

    whole_fit = fit_circle_taubin(noisy_points)
    best_arc_fit = fit_circle_best_arc(noisy_points)

    assert _center_error(best_arc_fit, (25.0, 40.0)) < _center_error(whole_fit, (25.0, 40.0))
    assert abs(best_arc_fit[2] - 30.0) <= 0.2
    assert best_arc_fit[3] <= 0.2


def main():
    test_clean_circle()
    test_deformed_arc_is_better_than_whole_contour_fit()
    test_outliers_are_ignored()
    print("PASS")


if __name__ == "__main__":
    main()