# case002

Case này dùng làm baseline cho kiểm thử nhận dạng đường thẳng của Geometry Engine V21.

## File Trong Case

- `input.jpg`: ảnh thật được copy từ workspace, dùng làm ảnh gốc.
- `cleaned.png`: chưa có. Cần sinh bằng V20 hoặc Cloud Run trước khi chạy Geometry Engine.
- `expected.json`: Ground Truth/schema placeholder cho line detection baseline.
- `README.md`: ghi chú testcase.

## Trạng Thái

`metadata.status` hiện là `needs_cleaned_image`.

## Cần Làm Tiếp

1. Chạy V20 hoặc Cloud Run với `input.jpg` để tạo ảnh sạch.
2. Lưu ảnh sạch vào đúng đường dẫn:

```text
tests/case002/cleaned.png
```

3. Sau khi có `cleaned.png`, cập nhật `expected.json` nếu có kích thước/đường thẳng chuẩn để so sánh sai số.

## Lưu Ý

Không cần nhập thủ công toàn bộ contour trước khi chạy app. `expected.json` là Ground Truth cho kiểm thử tự động, không phải dữ liệu người dùng phải nhập khi chạy app thật.