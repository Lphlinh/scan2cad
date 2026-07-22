"""Example metrology report for case001 using synthetic circle data."""

from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from metrology.geometry_metrics import overall_accuracy  # noqa: E402


def main() -> int:
    expected_circles = [
        {"center": (10.00, 10.00), "radius": 5.00},
        {"center": (40.00, 20.00), "radius": 8.00},
        {"center": (80.00, 50.00), "radius": 12.00},
    ]
    actual_circles = [
        {"center": (10.08, 10.00), "radius": 5.10},
        {"center": (40.19, 20.00), "radius": 7.80},
        {"center": (80.31, 50.00), "radius": 12.20},
    ]

    report = overall_accuracy(expected_circles, actual_circles)

    print("Metrology Accuracy Report - case001 demo")
    print("")
    for circle in report["circles"]:
        status = "PASS" if circle["pass"] else "FAIL"
        print(f"Circle #{circle['index']}")
        print(f"Center Error: {circle['center_error']:.2f} mm")
        print(f"Radius Error: {circle['radius_error']:.2f} mm")
        print(status)
        print("----------------")

    print(f"Average Center Error: {report['avg_center_error']:.2f} mm")
    print(f"Maximum Center Error: {report['max_center_error']:.2f} mm")
    print(f"Average Radius Error: {report['avg_radius_error']:.2f} mm")
    print(f"Maximum Radius Error: {report['max_radius_error']:.2f} mm")
    print(f"Circle PASS: {report['circle_pass']}")
    print(f"Circle FAIL: {report['circle_fail']}")
    print(f"Overall: {'PASS' if report['overall_pass'] else 'FAIL'}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
