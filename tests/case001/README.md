# case001

Case đầu tiên của Golden Dataset dùng để kiểm tra độ chính xác baseline cho Scan2CAD V21.

`expected.json` là Ground Truth dùng cho kiểm thử tự động. Đây không phải dữ liệu người dùng phải nhập khi chạy app thật.

## File Trong Case

- `input.jpg`: ảnh phôi mẫu dùng làm đầu vào.
- `expected.json`: dữ liệu hình học chuẩn dùng để kiểm thử tự động.
- `README.md`: ghi chú của testcase này.

## Khi Chạy App Thật

Người dùng không cần nhập thủ công toàn bộ contour, toàn bộ lỗ hoặc toàn bộ biên ngoài.

Quy trình chạy app thật:

1. App tự nhận các đường tròn.
2. Người dùng chọn 2 đường tròn mốc.
3. Người dùng nhập khoảng cách thật giữa 2 tâm.
4. Phần mềm tự scale toàn hình.

## Trạng Thái Ground Truth

`expected.json` hiện đang để trống các phần hình học:

- `outer`
- `circles`
- `arcs`
- `lines`
- `polygons`

Các phần này chỉ là Ground Truth để test tự động so sánh sai số khi cần. Không bắt buộc người dùng điền toàn bộ trước khi chạy app.

## Cần Bổ Sung

1. Khoảng cách thật giữa 2 tâm mốc nếu muốn kiểm thử scale.
2. Các kích thước chuẩn dùng để so sánh sai số nếu có.
3. Cập nhật `metadata.status` sau khi đã có số đo chuẩn.

Không yêu cầu:

1. Điền thủ công toàn bộ contour.
2. Điền thủ công toàn bộ lỗ.
3. Điền thủ công toàn bộ biên ngoài.