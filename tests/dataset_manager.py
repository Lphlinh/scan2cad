"""Golden Dataset manager for Scan2CAD V21 tests."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path


DATASET_ROOT = Path(__file__).resolve().parent
SCHEMA_PATH = DATASET_ROOT / "schema" / "expected.schema.json"
CASE_ID_PATTERN = re.compile(r"^case\d{3,}$")


DEFAULT_EXPECTED = {
    "version": 1,
    "scale": {
        "unit": "mm",
        "pixels_per_unit": None,
        "markers": [],
    },
    "outer": {
        "type": "contour",
        "points": [],
    },
    "circles": [],
    "arcs": [],
    "lines": [],
    "polygons": [],
    "metadata": {},
}


def _dataset_root(root=None):
    return Path(root).resolve() if root is not None else DATASET_ROOT


def _case_path(case_id, root=None):
    if not isinstance(case_id, str) or not CASE_ID_PATTERN.match(case_id):
        raise ValueError("case_id must match case001, case002, ...")
    return _dataset_root(root) / case_id


def _read_json(path):
    with Path(path).open("r", encoding="utf-8") as file:
        return json.load(file)


def _write_json(path, data):
    with Path(path).open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")


def _copy_default_expected():
    return json.loads(json.dumps(DEFAULT_EXPECTED))


def create_case(case_id, input_path=None, expected=None, root=None, overwrite=False):
    """Create a Golden Dataset case folder with expected.json."""
    case_dir = _case_path(case_id, root)
    if case_dir.exists() and not overwrite:
        raise FileExistsError(f"case already exists: {case_dir}")

    case_dir.mkdir(parents=True, exist_ok=True)
    expected_path = case_dir / "expected.json"
    input_target = case_dir / "input.jpg"

    if input_path is not None:
        source = Path(input_path)
        if not source.is_file():
            raise FileNotFoundError(f"input image not found: {source}")
        shutil.copyfile(source, input_target)

    save_expected(expected_path, expected if expected is not None else _copy_default_expected())
    return {
        "case_id": case_id,
        "case_dir": str(case_dir),
        "input_path": str(input_target),
        "expected_path": str(expected_path),
    }


def load_case(case_id, root=None):
    """Load a Golden Dataset case and its expected.json."""
    case_dir = _case_path(case_id, root)
    if not case_dir.is_dir():
        raise FileNotFoundError(f"case not found: {case_dir}")

    expected_path = case_dir / "expected.json"
    input_path = case_dir / "input.jpg"
    if not expected_path.is_file():
        raise FileNotFoundError(f"expected.json not found: {expected_path}")

    expected = load_expected(expected_path)
    return {
        "case_id": case_id,
        "case_dir": str(case_dir),
        "input_path": str(input_path),
        "expected_path": str(expected_path),
        "input_exists": input_path.is_file(),
        "expected": expected,
    }


def save_expected(path, expected):
    """Validate and save expected.json data."""
    errors = validate_expected_json(expected)
    if errors:
        raise ValueError("invalid expected.json: " + "; ".join(errors))

    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    _write_json(output_path, expected)
    return str(output_path)


def load_expected(path):
    """Load and validate an expected.json file."""
    expected = _read_json(path)
    errors = validate_expected_json(expected)
    if errors:
        raise ValueError("invalid expected.json: " + "; ".join(errors))
    return expected


def list_cases(root=None):
    """List dataset case IDs sorted by name."""
    dataset_root = _dataset_root(root)
    if not dataset_root.is_dir():
        return []

    return sorted(
        item.name
        for item in dataset_root.iterdir()
        if item.is_dir() and CASE_ID_PATTERN.match(item.name)
    )


def validate_expected_json(expected):
    """Return a list of validation errors for expected.json data."""
    errors = []
    if not isinstance(expected, dict):
        return ["expected must be an object"]

    required_keys = ["version", "scale", "outer", "circles", "arcs", "lines", "polygons", "metadata"]
    for key in required_keys:
        if key not in expected:
            errors.append(f"missing key: {key}")

    if errors:
        return errors

    if not isinstance(expected["version"], int) or expected["version"] < 1:
        errors.append("version must be a positive integer")

    scale = expected["scale"]
    if not isinstance(scale, dict):
        errors.append("scale must be an object")
    else:
        if scale.get("unit") != "mm":
            errors.append("scale.unit must be 'mm'")
        pixels_per_unit = scale.get("pixels_per_unit")
        if pixels_per_unit is not None and not _is_positive_number(pixels_per_unit):
            errors.append("scale.pixels_per_unit must be null or positive")
        markers = scale.get("markers", [])
        if not isinstance(markers, list):
            errors.append("scale.markers must be a list")

    outer = expected["outer"]
    if not isinstance(outer, dict):
        errors.append("outer must be an object")
    else:
        points = outer.get("points", [])
        if not isinstance(points, list):
            errors.append("outer.points must be a list")
        else:
            errors.extend(_validate_points(points, "outer.points"))

    for key in ("circles", "arcs", "lines", "polygons"):
        if not isinstance(expected[key], list):
            errors.append(f"{key} must be a list")

    if isinstance(expected.get("circles"), list):
        for index, circle in enumerate(expected["circles"]):
            errors.extend(_validate_circle(circle, f"circles[{index}]"))

    if isinstance(expected.get("arcs"), list):
        for index, arc in enumerate(expected["arcs"]):
            errors.extend(_validate_arc(arc, f"arcs[{index}]"))

    if isinstance(expected.get("lines"), list):
        for index, line in enumerate(expected["lines"]):
            errors.extend(_validate_line(line, f"lines[{index}]"))

    if isinstance(expected.get("polygons"), list):
        for index, polygon in enumerate(expected["polygons"]):
            if not isinstance(polygon, dict):
                errors.append(f"polygons[{index}] must be an object")
                continue
            errors.extend(_validate_points(polygon.get("points", []), f"polygons[{index}].points"))

    if not isinstance(expected["metadata"], dict):
        errors.append("metadata must be an object")

    return errors


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _is_positive_number(value):
    return _is_number(value) and value > 0


def _validate_point(point, name):
    if not isinstance(point, list) or len(point) != 2:
        return [f"{name} must be [x, y]"]
    if not all(_is_number(value) for value in point):
        return [f"{name} coordinates must be numbers"]
    return []


def _validate_points(points, name):
    if not isinstance(points, list):
        return [f"{name} must be a list"]
    errors = []
    for index, point in enumerate(points):
        errors.extend(_validate_point(point, f"{name}[{index}]"))
    return errors


def _validate_circle(circle, name):
    if not isinstance(circle, dict):
        return [f"{name} must be an object"]
    errors = []
    for key in ("cx", "cy", "r"):
        if key not in circle:
            errors.append(f"{name}.{key} is required")
        elif not _is_number(circle[key]):
            errors.append(f"{name}.{key} must be a number")
    if _is_number(circle.get("r")) and circle["r"] <= 0:
        errors.append(f"{name}.r must be positive")
    return errors


def _validate_arc(arc, name):
    if not isinstance(arc, dict):
        return [f"{name} must be an object"]
    errors = _validate_circle(arc, name)
    for key in ("start_angle", "end_angle"):
        if key not in arc:
            errors.append(f"{name}.{key} is required")
        elif not _is_number(arc[key]):
            errors.append(f"{name}.{key} must be a number")
    return errors


def _validate_line(line, name):
    if not isinstance(line, dict):
        return [f"{name} must be an object"]
    errors = []
    for key in ("start", "end"):
        if key not in line:
            errors.append(f"{name}.{key} is required")
        else:
            errors.extend(_validate_point(line[key], f"{name}.{key}"))
    return errors