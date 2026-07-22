# PipelineV21 Integration Layer

`PipelineV21` không thay thế Version 20.

`PipelineV21` chỉ là lớp tích hợp để chuẩn bị nối kết quả ảnh đã clean từ V20 hoặc Cloud Run sang Geometry Engine V21.

Pipeline dự kiến:

```text
V20
↓
Cloud Run
↓
cleaned.png
↓
PipelineV21
↓
Geometry Engine
↓
GeometryResult
↓
DXF
```

## Vai trò

- Không gọi GUI.
- Không gọi file dialog.
- Không gọi messagebox.
- Không gọi Cloud Run.
- Không copy code từ V20.
- Không refactor V20.

## Method

- `load_cleaned_image()`: chưa triển khai trong Phase 2, chờ module image I/O riêng.
- `extract_contours()`: chưa triển khai trong Phase 2, chờ module contour extraction riêng.
- `detect_circles()`: gọi `geometry.circle_detector` và `geometry.contour_analyzer`.
- `detect_lines()`: gọi `geometry.line_detector`.
- `build_geometry()`: gọi `geometry.geometry_result`.
- `apply_scale()`: gọi `geometry.scale`.
- `export_dxf()`: gọi `dxf.geometry_exporter`.

## Nguyên tắc tích hợp

V20 vẫn là baseline đang chạy ổn định. Trong Phase 2, V20 chỉ có thể trở thành nguồn tạo `cleaned.png` cho V21 ở bước sau. Geometry Engine V21 sẽ xử lý hình học độc lập và xuất DXF thử nghiệm qua `GeometryResult`.
