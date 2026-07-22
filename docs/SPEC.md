# SPEC

## 1. Mục Tiêu V21

Version 21 tập trung tăng độ chính xác khi chuyển ảnh phôi cơ khí sang DXF, nhưng không viết lại phần mềm từ đầu.

Nguyên tắc phát triển:

1. Giữ V20 làm baseline đang chạy được.
2. Phát triển V21 song song để không phá bản đang vận hành.
3. Không thay đổi license, Cloud Run API, GUI và quy trình xuất DXF hiện tại trong giai đoạn đầu.
4. Refactor chỉ được thực hiện từng bước sau khi đã có tài liệu, mẫu kiểm thử và tiêu chí so sánh rõ ràng.

Mục tiêu kỹ thuật chính của V21:

1. Tăng độ chính xác hình học của DXF.
2. Scale toàn bộ bản vẽ về đơn vị mm dựa trên mốc thật.
3. Nhận dạng tốt hơn đường thẳng, cung tròn và lỗ tròn.
4. Giữ lại dữ liệu hình thật, không làm mất sai lệch thực tế của phôi.

## 2. Đầu Vào

Đầu vào chính là ảnh chụp phôi cơ khí do người dùng cung cấp.

Đặc điểm ảnh đầu vào có thể gặp:

1. Ảnh có bụi, vết bẩn, dầu, xước hoặc nhiễu nền.
2. Có chữ viết tay, nét đánh dấu, vạch compa hoặc ghi chú trên phôi.
3. Nền có thể là gạch, gỗ, kim loại hoặc mặt bàn không đồng nhất.
4. Ánh sáng có thể không đều, có bóng đổ hoặc phản chiếu.
5. Người dùng sẽ cố gắng chụp vuông góc và phẳng, nhưng ảnh vẫn có thể còn sai lệch nhỏ.

Yêu cầu xử lý:

1. Không giả định ảnh đầu vào luôn sạch.
2. Không bỏ qua các chi tiết hình học thật chỉ vì ảnh có nhiễu.
3. Cần ưu tiên giữ biên dạng thật của phôi để phục vụ kiểm tra và đối chiếu.

## 3. Scale

Scale là yêu cầu bắt buộc để DXF có kích thước thực theo mm.

Quy trình scale mong muốn:

1. Người dùng vẽ 2 đường tròn mốc bằng compa trên phôi hoặc vùng tham chiếu.
2. Phần mềm nhận diện tâm của 2 đường tròn mốc.
3. Người dùng nhập khoảng cách thật giữa 2 tâm, đơn vị mm.
4. Phần mềm tính hệ số scale từ khoảng cách pixel sang khoảng cách thật.
5. Toàn bộ tọa độ và kích thước trong DXF phải được scale theo hệ số này.

Yêu cầu bắt buộc:

1. Phải đảm bảo tỉ lệ toàn hình sau khi scale.
2. Không được scale riêng từng vùng làm méo hình.
3. Khi đã có scale thực, mọi tọa độ DXF phải được hiểu là mm.
4. Nếu tâm mốc bị nhận diện sai, kết quả DXF có thể sai toàn cục nên cần có cơ chế kiểm tra/đối chiếu ở các bước sau của V21.

## 4. Đầu Ra

Đầu ra chính là file DXF.

DXF V21 cần có các layer sau:

| Layer | Nội dung | Màu |
| --- | --- | --- |
| `0` | Biên ngoài của phôi | Trắng |
| `LoTrong` | Lỗ trong theo đúng ảnh, giữ biên thật | Xanh lá |
| `DuongTron` | Đường tròn fit chính xác nhất của các lỗ/cung tròn | Vàng |
| `KichThuoc` | Kích thước/ghi chú kiểm tra, `text height = 20` | Đỏ |

Yêu cầu đầu ra:

1. DXF phải phục vụ được kiểm tra kích thước thực.
2. Các layer phải tách rõ biên ngoài, lỗ trong, đường tròn fit và ghi chú kiểm tra.
3. Biên thật không được bị xóa chỉ vì đã có hình fit lý tưởng.
4. Thông tin fit circle/arc/line phải bổ sung cho dữ liệu thật, không thay thế mù quáng dữ liệu thật.

## 5. Quy Tắc Hình Học

### Đường thẳng

1. Đường thẳng nên được nhận dạng thành `LINE` khi đủ điều kiện hình học.
2. Cạnh thẳng dài, ổn định không nên bị xuất thành quá nhiều đoạn nhỏ.
3. Chỉ dùng polyline cho đoạn cong, đoạn tự do hoặc vùng chưa đủ tin cậy để fit thành line.

### Cung tròn

1. Cung tròn nên được nhận dạng thành `ARC` khi đủ điều kiện.
2. Không nên chia cung tròn thành nhiều đoạn nhỏ nếu có đủ dữ liệu để fit cung.
3. Với cung tròn không đầy đủ, cần ưu tiên phần cung lớn nhất và ổn định nhất để fit.

### Lỗ tròn

1. Lỗ tròn phải được fit circle và xuất thành `CIRCLE` ở layer `DuongTron`.
2. Nếu lỗ tròn đủ rõ, circle fit phải đại diện chính xác nhất cho tâm và bán kính.
3. Nếu lỗ méo:
   - giữ biên thật ở layer `LoTrong`;
   - vẽ thêm đường tròn fit tốt nhất ở layer `DuongTron`.

### Giữ dữ liệu thật

Không được thay thế hoàn toàn hình thật bằng hình lý tưởng nếu việc đó làm mất dữ liệu thực tế.

Ví dụ:

1. Lỗ méo phải vẫn còn biên méo thật để người dùng thấy sai lệch.
2. Cạnh bị mẻ hoặc cong nhẹ không được tự động làm thẳng nếu làm sai kích thước thực.
3. Fit hình học chỉ nên dùng khi tăng độ chính xác đo đạc, không che giấu lỗi của phôi hoặc lỗi ảnh.

## 6. Những Vùng Cấm

Trong giai đoạn đầu của V21, tuyệt đối không đụng tới:

1. License.
2. `MACHINE_TOKEN`.
3. Cloud Run URL.
4. GUI hiện tại.
5. File V20 baseline `V20-scale-CloudRun-Thay.py`.

Các vùng này chỉ được xem như baseline vận hành. Mọi thay đổi liên quan phải có kế hoạch riêng, tiêu chí rollback và kiểm thử rõ ràng.