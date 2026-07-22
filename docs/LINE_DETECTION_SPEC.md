# LINE_DETECTION_SPEC

## 1. Mục Tiêu

Line Detection là tầng nhận dạng đường thẳng trong Geometry Engine V21. Mục tiêu là thay thế các polyline gồm nhiều đoạn nhỏ bằng entity `LINE` khi đủ điều kiện hình học, giúp DXF sạch hơn, ít entity hơn và chính xác hơn.

Line Detection phải tuân thủ triết lý của Geometry Engine:

```text
LINE
↓
ARC
↓
CIRCLE
↓
POLYLINE
```

Polyline chỉ được giữ lại khi contour không thể biểu diễn chính xác bằng `LINE`, `ARC` hoặc `CIRCLE`.

## 2. Đầu Vào

Đầu vào của Line Detection là contour hoặc tập điểm sau AI Cleaning.

Dữ liệu đầu vào có thể gồm:

1. Contour ngoài của phôi.
2. Contour trong của lỗ/rãnh.
3. Một đoạn contour đã được tách từ contour lớn.
4. Tập điểm pixel đã được scale sang mm ở bước sau.

Yêu cầu đầu vào:

1. Điểm phải giữ thứ tự dọc theo contour.
2. Không được tự ý xóa điểm làm mất biên thật.
3. Có thể có nhiễu nhẹ, răng cưa hoặc mép chưa hoàn toàn mượt.
4. Có thể gồm cả đoạn thẳng, cung tròn, cạnh cong nhẹ và vùng tự do.

## 3. Đầu Ra

Đầu ra là một hoặc nhiều `LINE`.

Mỗi `LINE` cần mô tả tối thiểu:

1. Điểm đầu.
2. Điểm cuối.
3. Hướng line.
4. Chiều dài.
5. Residual hoặc sai số fit.
6. Độ tin cậy/validation status nếu có.

Nếu contour không đạt tiêu chí line, kết quả phải để tầng sau xử lý tiếp bằng `ARC`, `CIRCLE` hoặc cuối cùng là `POLYLINE`.

## 4. Thuật Toán Đề Xuất

### Douglas-Peucker

Douglas-Peucker đơn giản hóa contour bằng cách giữ lại các điểm quan trọng.

Ưu điểm:

1. Nhanh.
2. Dễ dùng để tách contour thành các đoạn ứng viên.
3. Giúp tìm góc/cạnh chính trong contour.

Nhược điểm:

1. Phụ thuộc vào epsilon.
2. Epsilon quá lớn có thể làm mất chi tiết thật.
3. Không trực tiếp trả về line fit tối ưu.

Vai trò đề xuất:

Douglas-Peucker nên dùng ở bước phân đoạn ban đầu để tìm các đoạn ứng viên, không nên là quyết định cuối cùng để xuất `LINE`.

### Least Squares Line Fit

Least Squares Line Fit tìm đường thẳng tối ưu theo nghĩa sai số bình phương nhỏ nhất.

Ưu điểm:

1. Cho line ổn định khi điểm ít nhiễu.
2. Dễ tính residual, RMS error và max deviation.
3. Phù hợp để refine line sau khi đã có đoạn ứng viên.

Nhược điểm:

1. Nhạy với outlier.
2. Có thể bị lệch nếu contour có điểm bẩn hoặc đoạn cong trộn vào.

Vai trò đề xuất:

Least Squares nên là bước fit chính cho các đoạn đã được tách tương đối sạch.

### PCA

PCA xem tập điểm như một đám mây điểm và lấy trục phương sai lớn nhất làm hướng đường thẳng.

Ưu điểm:

1. Tính hướng line tốt.
2. Cho chỉ số straightness thông qua tỷ lệ phương sai trục phụ/trục chính.
3. Hữu ích để phát hiện đoạn dài, hẹp, gần thẳng.

Nhược điểm:

1. Không tự xác định điểm đầu/cuối theo contour.
2. Vẫn nhạy với outlier nếu chưa lọc.
3. Không phân biệt tốt đoạn thẳng và cung rất dài nếu chỉ nhìn PCA.

Vai trò đề xuất:

PCA nên dùng để đánh giá straightness, hướng line và aspect ratio hình học của đoạn ứng viên.

### RANSAC

RANSAC fit line bằng cách lấy mẫu nhiều lần và chọn mô hình có nhiều inlier nhất.

Ưu điểm:

1. Chống outlier tốt.
2. Phù hợp với contour nhiễu, cạnh bẩn hoặc có điểm lạc.
3. Giúp tách phần line thật khỏi nhiễu.

Nhược điểm:

1. Cần chọn tham số inlier threshold, số vòng lặp.
2. Có thể tốn thời gian hơn Least Squares.
3. Có tính ngẫu nhiên nếu không cố định seed.

Vai trò đề xuất:

RANSAC nên dùng khi đoạn ứng viên có nhiễu hoặc khi Least Squares cho residual cao.

### Hough Line

Hough Line phát hiện line trực tiếp trên ảnh raster.

Ưu điểm:

1. Mạnh trong bài toán phát hiện line trên ảnh.
2. Có thể tìm line bị đứt đoạn.

Nhược điểm:

1. Làm việc ở mức pixel/image, không trực tiếp theo contour cơ khí.
2. Dễ tạo line không thuộc biên thật.
3. Phụ thuộc tham số accumulator, threshold, min line length.
4. Không phù hợp làm quyết định cuối cùng trong pipeline CAD primitive.

Vai trò đề xuất:

Hough Line không nên là thuật toán chính. Chỉ nên dùng như công cụ gợi ý hoặc debug trong trường hợp contour quá đứt đoạn, sau đó vẫn phải validation bằng contour geometry.

## 5. Tổ Hợp Thuật Toán Phù Hợp Nhất

Đề xuất cho Scan2CAD:

1. Dùng Douglas-Peucker để chia contour thành các đoạn ứng viên.
2. Dùng PCA để đánh giá đoạn nào dài, hẹp và gần thẳng.
3. Dùng Least Squares Line Fit để fit line chính xác cho từng đoạn ứng viên.
4. Dùng RANSAC khi đoạn có nhiễu hoặc outlier.
5. Dùng validation để quyết định xuất `LINE` hay trả về cho `ARC`, `CIRCLE`, `POLYLINE`.

Pipeline đề xuất:

```text
Contour points
↓
Douglas-Peucker segmentation
↓
Candidate segment
↓
PCA straightness check
↓
Least Squares Line Fit
↓
RANSAC fallback nếu nhiễu
↓
Validation
↓
LINE hoặc reject
```

## 6. Tiêu Chí Được Phép Trở Thành LINE

Một contour hoặc đoạn contour chỉ được xuất thành `LINE` khi đạt các tiêu chí hình học.

Các tiêu chí cần đánh giá:

1. Số điểm tối thiểu:
   - Đoạn cần đủ điểm để fit line đáng tin cậy.
   - Đoạn quá ít điểm dễ gây line giả.
2. Độ dài tối thiểu:
   - Line phải đủ dài để có ý nghĩa cơ khí.
   - Đoạn quá ngắn nên giữ lại hoặc gộp vào đoạn lân cận nếu hợp lý.
3. Residual:
   - Sai số trung bình từ điểm contour tới line phải thấp.
   - Residual nên đánh giá sau scale sang mm khi có scale.
4. Max deviation:
   - Không điểm nào được lệch quá lớn so với line fit.
   - Max deviation giúp phát hiện cạnh cong, răng cưa hoặc outlier.
5. RMS error:
   - RMS error cho biết sai số tổng thể của fit.
6. Straightness:
   - Đoạn phải có phương sai theo trục phụ nhỏ so với trục chính.
   - PCA có thể dùng để đo chỉ số này.
7. Aspect ratio:
   - Đoạn ứng viên nên dài và hẹp.
   - Nếu vùng có width/height cân bằng như circle/polygon, không nên fit line duy nhất.
8. Hướng ổn định:
   - Hướng tiếp tuyến dọc contour không được dao động lớn.
9. Không làm mất chi tiết:
   - Fit line không được xóa góc, rãnh, lõm hoặc mẻ thật.

Chưa cần chốt ngưỡng số cố định ở giai đoạn đầu. Ngưỡng nên được hiệu chỉnh bằng Golden Dataset.

## 7. Khi Nào Không Được Gộp Thành LINE

Không được xuất `LINE` khi:

1. Cạnh cong nhẹ nhưng có ý nghĩa cơ khí.
2. Đoạn là cung tròn hoặc một phần của lỗ/cung.
3. Biên tự do không có hướng thẳng ổn định.
4. Contour nhiễu làm residual hoặc max deviation cao.
5. Đoạn có nhiều góc nhỏ liên tiếp.
6. Fit line làm mất dữ liệu thật của phôi.
7. Đoạn quá ngắn hoặc quá ít điểm.
8. Có dấu hiệu thuộc `ARC` hoặc `CIRCLE` tốt hơn.

Quy tắc quan trọng: không làm thẳng hình thật chỉ để DXF nhìn đẹp hơn. Nếu line fit làm sai kích thước, phải reject.

## 8. Validation

Line Detection phải có validation trước khi tạo `LINE`.

Các chỉ số đề xuất:

| Chỉ số | Ý nghĩa |
| --- | --- |
| `residual` | Sai số trung bình từ điểm tới line. |
| `max_deviation` | Sai số lớn nhất từ một điểm tới line. |
| `rms_error` | Căn trung bình bình phương sai số, phản ánh độ lệch tổng thể. |
| `line_length` | Chiều dài line, dùng để loại đoạn quá ngắn. |
| `angle_stability` | Độ ổn định hướng/tangent dọc contour. |
| `straightness` | Tỷ lệ phương sai phụ/chính từ PCA. |
| `inlier_ratio` | Tỷ lệ điểm nằm trong ngưỡng line nếu dùng RANSAC. |

Validation nên trả về:

1. `PASS` nếu đoạn đủ điều kiện xuất `LINE`.
2. `FAIL` nếu không đủ điều kiện.
3. Lý do fail để debug, ví dụ residual cao, max deviation cao, đoạn quá ngắn hoặc angle không ổn định.

## 9. Vai Trò Trong Geometry Engine

Line Detection nằm sau Contour Analyzer và trước Arc/Circle Detection.

Pipeline:

```text
AI Cleaning
↓
Contour
↓
Contour Analyzer
↓
Line Detection
↓
Arc Detection
↓
Circle Detection
↓
GeometryResult
```

Vai trò:

1. Nhận contour hoặc đoạn contour từ Contour Analyzer.
2. Tìm các đoạn thẳng đáng tin cậy.
3. Xuất `LINE` cho các đoạn đạt validation.
4. Trả phần không đạt cho `ARC`, `CIRCLE` hoặc `POLYLINE`.
5. Giảm số lượng polyline nhỏ trong DXF.
6. Giữ kích thước cơ khí đúng hơn so với vector hóa thuần pixel.

## 10. Roadmap Triển Khai

### Phase 1: Fit Một LINE

Mục tiêu:

1. Nhận một tập điểm.
2. Fit một line bằng Least Squares/PCA.
3. Tính residual, max deviation, RMS error, line length.
4. Trả `PASS/FAIL`.

### Phase 2: Tách Nhiều LINE Từ Một Contour

Mục tiêu:

1. Dùng Douglas-Peucker để tìm điểm gãy.
2. Chia contour thành nhiều đoạn ứng viên.
3. Fit line từng đoạn.
4. Reject đoạn cong hoặc đoạn không ổn định.

### Phase 3: Merge Các LINE Đồng Hướng

Mục tiêu:

1. Gộp các line liền kề có cùng hướng.
2. Kiểm tra khoảng cách/gap giữa các đoạn.
3. Không gộp qua góc thật hoặc chi tiết cơ khí.

### Phase 4: Validation

Mục tiêu:

1. Chuẩn hóa bộ chỉ số validation.
2. Ghi lý do PASS/FAIL.
3. So sánh với Golden Dataset.
4. Hiệu chỉnh ngưỡng bằng case thật.

## 11. Kết Luận

Line Detection là bước đầu tiên trong ưu tiên CAD Primitive của Geometry Engine. Thuật toán phù hợp nhất cho Scan2CAD là tổ hợp Douglas-Peucker để phân đoạn, PCA để đánh giá straightness, Least Squares để fit line, và RANSAC để xử lý nhiễu/outlier. Hough Line không nên làm thuật toán chính vì không bám trực tiếp vào contour cơ khí và khó kiểm soát sai số CAD.
