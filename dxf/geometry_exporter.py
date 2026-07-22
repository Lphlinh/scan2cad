"""DXF exporter for V21 intermediate geometry results."""

from __future__ import annotations

from pathlib import Path

import ezdxf


DXF_VERSION = "R2010"
LAYER_OUTER = "0"
LAYER_TRUE_INNER = "LoTrong"
LAYER_FIT_CIRCLE = "DuongTron"
LAYER_DIMENSION = "KichThuoc"


def _validate_output_path(output_path) -> Path:
    path = Path(output_path)
    if not str(path).strip():
        raise ValueError("output_path must not be empty.")
    if path.exists() and path.is_dir():
        raise ValueError("output_path must be a file path, not a directory.")
    if path.suffix.lower() != ".dxf":
        raise ValueError("output_path must end with .dxf.")
    if not path.parent.exists():
        raise FileNotFoundError(f"output directory does not exist: {path.parent}")
    return path


def _ensure_layers(doc) -> None:
    doc.layers.get(LAYER_OUTER).dxf.color = 7
    if LAYER_TRUE_INNER not in doc.layers:
        doc.layers.new(LAYER_TRUE_INNER, dxfattribs={"color": 3})
    if LAYER_FIT_CIRCLE not in doc.layers:
        doc.layers.new(LAYER_FIT_CIRCLE, dxfattribs={"color": 2})
    if LAYER_DIMENSION not in doc.layers:
        doc.layers.new(LAYER_DIMENSION, dxfattribs={"color": 1})


def export_geometry_to_dxf(geometry_result, output_path):
    """Export PASS circles from a GeometryResult into a DXF file."""
    path = _validate_output_path(output_path)
    doc = ezdxf.new(DXF_VERSION)
    _ensure_layers(doc)
    msp = doc.modelspace()

    for circle in geometry_result.circles:
        if circle.status != "PASS":
            continue
        if circle.radius <= 0:
            raise ValueError("circle radius must be positive.")
        msp.add_circle(
            (float(circle.cx), float(circle.cy)),
            radius=float(circle.radius),
            dxfattribs={"layer": LAYER_FIT_CIRCLE},
        )

    doc.saveas(path)
    return path
