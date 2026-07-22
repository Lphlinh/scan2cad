# ACCURACY_RULES

## 1. Chuẩn Sai Số

Chuẩn sai số chung cho kích thước trong DXF V21 là `<= 1 mm`.

Chuẩn này áp dụng cho:

1. Độ dài đoạn thẳng.
2. Khoảng cách giữa các đỉnh đa giác.
3. Khoảng cách giữa tâm các đường tròn.
4. Kích thước biên ngoài.
5. Kích thước lỗ trong.

Chuẩn sai số riêng cho tâm đường tròn là `<= 0.2 mm`.

Nguyên tắc:

1. Sai số được đánh giá sau khi đã scale sang hệ mm.
2. Không chấp nhận kết quả nhìn đẹp nhưng sai kích thước.
3. Khi có xung đột giữa làm đẹp hình và giữ đúng kích thước, ưu tiên giữ đúng kích thước.

## 2. Scale

Scale bắt buộc dựa trên 2 đường tròn mốc do người dùng vẽ.

Yêu cầu:

1. Tâm của 2 đường tròn mốc phải được xác định chính xác.
2. Người dùng nhập khoảng cách thật giữa 2 tâm, đơn vị mm.
3. Hệ số scale phải được áp dụng cho toàn bộ hình.
4. Không dùng kích thước pixel thô khi đã có scale thực.
5. Sau khi scale, mọi tọa độ DXF phải nằm trong hệ mm.

Rủi ro cần kiểm soát:

1. Nhận diện sai tâm mốc sẽ làm sai toàn bộ bản vẽ.
2. Người dùng nhập sai khoảng cách thật sẽ làm sai toàn bộ tỉ lệ.
3. Scale không đồng nhất theo từng vùng sẽ làm méo hình và không được chấp nhận.

## 3. Đường Tròn Và Cung Tròn

Quy tắc chung:

1. Không xuất đường tròn bằng nhiều cung nhỏ nếu có thể fit circle.
2. Nếu contour gần tròn hoặc cung tròn đủ lớn, phải fit circle.
3. Khi không nhận diện được đường tròn hoàn chỉnh, ưu tiên lấy cung lớn nhất đáng tin cậy để fit circle.
4. Không dùng ngưỡng cố định theo số độ cung.
5. Phải đánh giá theo hình học thực tế, độ ổn định contour và chất lượng dữ liệu điểm.

Với lỗ tròn:

1. Lỗ tròn rõ phải xuất thêm `CIRCLE` ở layer `DuongTron`.
2. Tâm circle fit phải đạt sai số `<= 0.2 mm` khi có dữ liệu kiểm chứng.
3. Bán kính/đường kính phải tuân theo chuẩn sai số chung `<= 1 mm`.

Với lỗ méo:

1. Giữ biên thật ở layer `LoTrong`.
2. Vẽ thêm circle fit ở layer `DuongTron`.
3. Không xóa biên thật chỉ vì đã có circle fit.

Với cung tròn:

1. Cung tròn đủ tin cậy nên được fit thành `ARC`.
2. Nếu dữ liệu cung không ổn định, giữ contour/polyline thật thay vì ép thành cung sai.
3. Không chia nhỏ cung thành nhiều đoạn nếu fit cung cho kết quả ổn định hơn và đúng kích thước hơn.

## 4. Đường Thẳng

Quy tắc:

1. Không xuất cạnh thẳng thành quá nhiều đoạn nhỏ nếu có thể fit thành `LINE`.
2. Phải ưu tiên phát hiện các đoạn thẳng dài, ổn định.
3. Đường thẳng fit phải giữ đúng vị trí và chiều dài theo chuẩn sai số chung.
4. Các đoạn cong/tự do mới cho phép dùng polyline.

Không được:

1. Làm thẳng đoạn thực tế đang cong/méo nếu điều đó làm mất dữ liệu thật.
2. Gộp nhiều đoạn khác hướng thành một line chỉ để giảm số entity.
3. Ưu tiên giảm dung lượng DXF hơn độ chính xác hình học.

## 5. DXF Layers

DXF V21 phải dùng các layer sau:

| Layer | Nội dung | Màu | Ghi chú |
| --- | --- | --- | --- |
| `0` | Biên ngoài | Trắng | Biên ngoài của phôi sau khi xử lý. |
| `LoTrong` | Lỗ trong theo ảnh | Xanh lá | Giữ biên thật của lỗ, kể cả khi lỗ méo. |
| `DuongTron` | Đường tròn fit chính xác nhất | Vàng | Chứa `CIRCLE` hoặc hình học tròn fit từ lỗ/cung tròn. |
| `KichThuoc` | Kích thước/ghi chú kiểm tra | Đỏ | `text height = 20`. |

Nguyên tắc layer:

1. Không trộn biên thật và hình fit vào cùng một layer nếu làm khó kiểm tra.
2. Layer `LoTrong` dùng để giữ dữ liệu thật của lỗ.
3. Layer `DuongTron` dùng để biểu diễn hình fit tốt nhất, không thay thế layer `LoTrong`.
4. Layer `KichThuoc` chỉ dùng cho kích thước hoặc ghi chú kiểm tra.

## 6. Nguyên Tắc Kiểm Thử

Quy tắc kiểm thử:

1. Mọi ảnh mẫu đều áp dụng chuẩn sai số tối đa.
2. Không cần phân loại ảnh theo độ chính xác thấp/cao.
3. Mỗi thay đổi phải so sánh với V20 baseline.
4. Không chấp nhận tối ưu làm đẹp hình nhưng làm sai kích thước.
5. Không chấp nhận thay đổi làm mất dữ liệu biên thật của phôi.

Khi đánh giá một thay đổi:

1. So sánh DXF V21 với kết quả V20 baseline.
2. Kiểm tra sai số kích thước sau scale.
3. Kiểm tra tâm đường tròn mốc và tâm lỗ tròn.
4. Kiểm tra biên ngoài, lỗ trong, đường thẳng và cung tròn.
5. Kiểm tra layer DXF có đúng quy ước hay không.

Tiêu chí ưu tiên:

1. Đúng kích thước hơn.
2. Giữ dữ liệu thật tốt hơn.
3. Fit line/circle/arc chính xác hơn.
4. Dễ kiểm tra và đối chiếu hơn.