# Golden Dataset

Golden Dataset là bộ testcase chuẩn để đánh giá mọi thay đổi thuật toán Scan2CAD V21. Mỗi testcase gồm ảnh đầu vào và file `expected.json` mô tả kết quả hình học kỳ vọng theo đơn vị mm.

## Cấu Trúc

```text
tests/
├── case001/
│   ├── input.jpg
│   └── expected.json
├── case002/
│   ├── input.jpg
│   └── expected.json
├── dataset_manager.py
├── evaluator.py
├── README.md
└── schema/
    └── expected.schema.json
```

## Cách Đặt Tên Case

Tên testcase dùng dạng:

```text
case001
case002
case003
```

Quy tắc:

1. Luôn dùng prefix `case`.
2. Luôn dùng ít nhất 3 chữ số.
3. Không đổi tên case sau khi đã dùng để so sánh baseline.
4. Mỗi case chỉ chứa một ảnh đầu vào chính tên `input.jpg` và một file kỳ vọng tên `expected.json`.

## Cách Tạo Testcase Mới

Có thể tạo thủ công:

```text
tests/case001/input.jpg
tests/case001/expected.json
```

Hoặc dùng helper trong Python:

```python
from tests.dataset_manager import create_case

create_case("case001", input_path="path/to/input.jpg")
```

Nếu chưa có ảnh, có thể tạo thư mục và `expected.json` trước:

```python
from tests.dataset_manager import create_case

create_case("case002")
```

## Cách Lưu expected.json

Dùng `save_expected()` để kiểm tra cấu trúc trước khi ghi:

```python
from tests.dataset_manager import save_expected

expected = {
    "version": 1,
    "scale": {
        "unit": "mm",
        "pixels_per_unit": None,
        "markers": []
    },
    "outer": {
        "type": "contour",
        "points": []
    },
    "circles": [],
    "arcs": [],
    "lines": [],
    "polygons": [],
    "metadata": {
        "note": "baseline case"
    }
}

save_expected("tests/case001/expected.json", expected)
```

## Ý Nghĩa expected.json

`expected.json` mô tả hình học đúng để so sánh với kết quả thuật toán:

- `scale`: đơn vị, thông tin scale và marker scale nếu có.
- `outer`: biên ngoài kỳ vọng.
- `circles`: các đường tròn/lỗ tròn kỳ vọng, gồm tâm và bán kính.
- `arcs`: các cung tròn kỳ vọng.
- `lines`: các đoạn thẳng kỳ vọng.
- `polygons`: các đa giác kỳ vọng.
- `metadata`: ghi chú, nguồn dữ liệu, người tạo, ngày tạo, hoặc thông tin đo kiểm.

Golden Dataset phải phục vụ đánh giá sau này:

- Center Error.
- Radius Error.
- Length Error.
- Overall PASS / FAIL.

## Kiểm Tra expected.json

Dùng `validate_expected_json()` để lấy danh sách lỗi:

```python
from tests.dataset_manager import load_expected, validate_expected_json

expected = load_expected("tests/case001/expected.json")
errors = validate_expected_json(expected)
```

Nếu `errors` là danh sách rỗng, file hợp lệ theo chuẩn hiện tại.