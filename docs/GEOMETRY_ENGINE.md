# GEOMETRY_ENGINE

## 1. Triết Lý Geometry Engine V21

Geometry Engine là tầng quyết định hình học cuối cùng của Scan2CAD V21. AI không được quyết định đối tượng CAD cuối cùng.

Vai trò của AI:

1. Tách nền.
2. Làm sạch ảnh.
3. Giữ nguyên biên.
4. Giữ nguyên tỷ lệ.
5. Trả về ảnh đủ sạch để xử lý hình học.

Vai trò của Geometry Engine:

1. Phân tích contour.
2. Nhận dạng primitive hình học.
3. Quyết định `LINE`, `ARC`, `CIRCLE`, `POLYLINE`.
4. Phân biệt biên ngoài, lỗ trong và các đối tượng cơ khí.
5. Kiểm tra sai số hình học.
6. Chuẩn bị dữ liệu đúng layer để xuất DXF.

Mục tiêu của Geometry Engine không phải làm hình nhìn đẹp hơn, mà là làm DXF đúng kích thước hơn. Với V21, mục tiêu là giảm sai số tổng thể từ khoảng 2 mm xuống `<= 1 mm`, và sai số tâm lỗ tròn xuống `<= 0.2 mm`.

### Design Rule: Ưu Tiên CAD Primitive

Geometry Engine luôn ưu tiên tạo CAD Primitive thay vì polyline. Polyline chỉ được dùng khi hình học không thể biểu diễn chính xác bằng `LINE`, `ARC` hoặc `CIRCLE`.

Thứ tự ưu tiên khi tái tạo hình học:

1. `LINE`
2. `ARC`
3. `CIRCLE`
4. `POLYLINE`

Nguyên tắc áp dụng:

1. Đường thẳng dài không được xuất thành nhiều đoạn nhỏ nếu có thể fit thành `LINE` mà vẫn giữ đúng kích thước.
2. Đường tròn không được xuất thành nhiều arc/polyline nếu có thể fit thành `CIRCLE` đáng tin cậy.
3. Cung tròn nên xuất thành `ARC` khi đủ điều kiện hình học và residual đạt yêu cầu.
4. `POLYLINE` chỉ là lựa chọn cuối cho biên tự do, contour nhiễu, lỗ méo hoặc vùng không thể fit primitive ổn định.
5. Potrace chỉ nên là fallback cho contour không thể nhận dạng thành primitive bằng Geometry Engine.

## 2. Pipeline Tổng Thể

```text
Input Image

↓

AI Cleaning

↓

Binary Image

↓

Outer Contour

↓

Inner Contours

↓

Geometry Primitive Detection

↓

Mechanical Interpretation

↓

Geometry Validation

↓

DXF Export
```

Ý nghĩa từng tầng:

| Tầng | Vai trò |
| --- | --- |
| `Input Image` | Ảnh chụp phôi cơ khí, có thể còn nhiễu, bụi, chữ viết tay, nền không đồng nhất. |
| `AI Cleaning` | Làm sạch nền và nhiễu nhưng không quyết định hình học CAD. |
| `Binary Image` | Ảnh nhị phân dùng để tìm contour. |
| `Outer Contour` | Biên ngoài của phôi. |
| `Inner Contours` | Các lỗ, rãnh hoặc vùng rỗng bên trong. |
| `Geometry Primitive Detection` | Fit line, arc, circle hoặc giữ polyline. |
| `Mechanical Interpretation` | Hiểu ý nghĩa cơ khí của primitive: biên, lỗ, cạnh, cung, tâm. |
| `Geometry Validation` | Đo residual, circularity, straightness, angle error, radius error. |
| `DXF Export` | Xuất DXF đúng layer và đúng đơn vị mm. |

## 3. Outer Contour

Outer contour là contour ngoài đại diện cho biên dạng tổng thể của phôi.

Yêu cầu:

1. Lấy contour ngoài lớn nhất hoặc contour ngoài có ý nghĩa cơ khí nhất.
2. Loại bỏ nhiễu nhỏ nằm ngoài phôi.
3. Giữ nguyên hình dạng thật của biên.
4. Không làm thay đổi kích thước thực.
5. Không tự động làm thẳng, bo tròn hoặc lý tưởng hóa biên ngoài nếu chưa qua tầng primitive detection và validation.

Đề xuất xử lý:

1. Dùng connected components hoặc contour area để loại nhiễu nhỏ.
2. Dùng hierarchy của contour để phân biệt outer contour và inner contours.
3. Dùng morphology rất thận trọng nếu cần nối nét đứt, vì morphology có thể làm thay đổi kích thước thật.
4. Giữ bản contour gốc làm dữ liệu audit.
5. Tạo bản contour đơn giản hóa chỉ để phục vụ fit primitive, không thay thế contour thật.

Điểm cần tránh:

1. Không dùng smoothing quá mạnh làm mất góc.
2. Không dùng threshold/morphology khiến biên bị phình hoặc co.
3. Không tự ý xóa phần lõm, cạnh mẻ hoặc sai lệch thật của phôi.

## 4. Inner Contours

Inner contours là các contour nằm bên trong outer contour, thường đại diện cho lỗ, rãnh, khe hoặc vùng rỗng.

Yêu cầu:

1. Phát hiện tất cả lỗ.
2. Không làm mất lỗ nhỏ.
3. Không tự ý xóa contour.
4. Giữ biên thật của lỗ ở layer `LoTrong`.
5. Chỉ thêm primitive fit ở layer khác, không thay thế dữ liệu thật.

Đề xuất xử lý:

1. Dùng contour hierarchy để lấy contour con.
2. Dùng ngưỡng diện tích tối thiểu theo đơn vị mm sau scale, không chỉ theo pixel thô.
3. Với contour rất nhỏ, đánh dấu là `candidate` thay vì xóa ngay.
4. Với lỗ có hình gần tròn, chạy circle fitting.
5. Với lỗ không tròn, vẫn giữ contour thật và chỉ thêm primitive nếu fitting đạt chất lượng.

Điểm cần tránh:

1. Không loại lỗ nhỏ chỉ vì diện tích pixel thấp.
2. Không coi mọi inner contour là nhiễu.
3. Không ép mọi inner contour thành circle.

## 5. Line Detection

Line detection dùng để chuyển các đoạn contour thẳng thành entity `LINE`.

### Thuật toán phù hợp

| Thuật toán | Ưu điểm | Nhược điểm | Mức phù hợp |
| --- | --- | --- | --- |
| Douglas-Peucker | Đơn giản, nhanh, giảm số điểm tốt | Có thể làm mất chi tiết nếu epsilon lớn | Phù hợp làm bước phân đoạn ban đầu |
| Least Squares Line Fit | Fit đường thẳng ổn định từ tập điểm | Nhạy với outlier | Phù hợp sau khi đã có đoạn ứng viên |
| RANSAC Line Fit | Chống outlier tốt | Cần tham số số vòng lặp/ngưỡng inlier | Phù hợp với contour nhiễu hoặc cạnh bị bẩn |
| Hough Line | Tìm line trong ảnh tốt | Làm việc trên pixel/image, dễ sinh line không gắn với contour cơ khí | Chỉ nên dùng phụ trợ, không làm quyết định chính |

Đề xuất cho Scan2CAD:

1. Dùng Douglas-Peucker để chia contour thành đoạn ứng viên.
2. Với mỗi đoạn ứng viên, dùng Least Squares Line Fit để tính line chính xác.
3. Nếu đoạn có nhiễu hoặc outlier, dùng RANSAC Line Fit trước rồi fit lại bằng Least Squares trên inliers.
4. Chỉ xuất `LINE` nếu validation đạt yêu cầu straightness và residual.

### Khi nào được phép gộp thành LINE

Một đoạn contour được phép gộp thành `LINE` khi:

1. Độ lệch vuông góc trung bình của điểm tới line nhỏ.
2. Độ lệch lớn nhất không vượt ngưỡng sai số cho phép sau scale.
3. Đoạn đủ dài để có ý nghĩa cơ khí.
4. Hướng line ổn định.
5. Gộp line không làm mất góc, rãnh, lõm hoặc chi tiết thật.

### Khi nào phải giữ POLYLINE

Phải giữ `POLYLINE` khi:

1. Đoạn có độ cong rõ.
2. Residual line lớn hoặc không ổn định.
3. Đoạn quá ngắn để fit line đáng tin cậy.
4. Có nhiều góc nhỏ hoặc chi tiết cơ khí nằm trên đoạn.
5. Fit line làm sai kích thước hoặc làm mất dữ liệu thật.

## 6. Arc Detection

Arc detection dùng để nhận dạng các cung tròn không khép kín và xuất entity `ARC` khi đủ tin cậy.

### Thuật toán phù hợp

| Thuật toán | Ưu điểm | Nhược điểm | Mức phù hợp |
| --- | --- | --- | --- |
| Segment by curvature | Tách đoạn cong dựa trên biến thiên hướng tiếp tuyến | Nhạy với nhiễu nếu contour chưa ổn định | Phù hợp để tìm đoạn ứng viên |
| Sliding window circle fit | Tìm cung bằng cách fit circle trên cửa sổ điểm | Cần chọn kích thước cửa sổ hợp lý | Phù hợp cho contour có nhiều đoạn cong/thẳng |
| RANSAC Circle/Arc Fit | Chống outlier tốt | Cần tham số và có thể tốn thời gian | Phù hợp khi cung bị nhiễu hoặc thiếu điểm |
| Least Squares Circle Fit trên đoạn cung | Tính tâm/bán kính ổn định khi đoạn đã sạch | Nhạy với outlier | Phù hợp sau bước phân đoạn |

Đề xuất cho Scan2CAD:

1. Tính hướng tiếp tuyến hoặc curvature dọc contour.
2. Chia contour thành các đoạn thẳng, đoạn cong và đoạn không ổn định.
3. Với đoạn cong, chạy circle fit để tìm tâm và bán kính.
4. Xác định góc bắt đầu/kết thúc từ điểm đầu/cuối của đoạn cung.
5. Xuất `ARC` nếu radius ổn định, residual thấp và cung có ý nghĩa cơ khí.

### Cách phát hiện cung tròn

Quy trình đề xuất:

1. Lấy chuỗi điểm contour theo thứ tự.
2. Làm mượt nhẹ tọa độ hoặc hướng tiếp tuyến, không làm biến dạng contour thật.
3. Tính curvature hoặc góc đổi hướng cục bộ.
4. Gom các vùng có curvature tương đối ổn định thành ứng viên cung.
5. Fit circle trên từng ứng viên.
6. Đánh giá residual, độ ổn định bán kính và độ phủ cung.
7. Nếu đạt ngưỡng validation, xuất `ARC`.

### Cách chia contour thành nhiều cung

1. Dùng điểm gãy curvature để tách đoạn.
2. Dùng Douglas-Peucker để tìm góc/cạnh lớn, sau đó kiểm tra đoạn giữa các điểm gãy.
3. Dùng sliding window để phát hiện vùng có cùng tâm/bán kính gần nhau.
4. Merge các đoạn cung liền kề nếu chúng có cùng tâm, bán kính và hướng đủ gần.

### Khi nào xuất ARC

Xuất `ARC` khi:

1. Đoạn không đủ để tạo circle khép kín nhưng có curvature ổn định.
2. Circle fit trên đoạn có residual thấp.
3. Radius không dao động lớn theo các cửa sổ con.
4. Góc cung đủ ý nghĩa về mặt cơ khí.
5. Xuất arc giúp chính xác hơn polyline mà không làm mất dữ liệu thật.

Giữ `POLYLINE` khi:

1. Đoạn cong không ổn định.
2. Có nhiễu hoặc méo quá lớn.
3. Fit arc làm sai biên thật.
4. Đoạn có hình tự do, không phải cung cơ khí.

## 7. Circle Detection

Circle detection là phần quan trọng nhất để đạt sai số tâm lỗ `<= 0.2 mm`.

Không dùng Hough Circle làm thuật toán chính. Hough Circle có thể hữu ích trong ảnh raster, nhưng không phải lựa chọn chính cho Scan2CAD vì mục tiêu là fitting hình học trên contour đã có.

Pipeline circle detection:

```text
Contour

↓

Fit Circle

↓

Residual

↓

Đánh giá chất lượng

↓

Xuất CIRCLE
```

### Vì sao không dùng Hough Circle làm chính

Hough Circle:

1. Làm việc trên ảnh pixel, không trực tiếp trên contour cơ khí.
2. Nhạy với tham số accumulator, min/max radius và threshold.
3. Có thể phát hiện circle nhìn đúng trên ảnh nhưng không tối ưu sai số hình học.
4. Không phù hợp làm thuật toán quyết định cuối cùng khi cần sai số tâm `<= 0.2 mm`.

Hough Circle chỉ nên dùng như công cụ gợi ý ứng viên trong trường hợp contour bị đứt hoặc khó tách, sau đó vẫn phải fit hình học và validation.

### Thuật toán fit circle

| Thuật toán | Ưu điểm | Nhược điểm | Mức phù hợp |
| --- | --- | --- | --- |
| Least Squares Circle Fit | Dễ triển khai, nhanh, fit trực tiếp từ tập điểm | Nhạy với outlier, có thể bias nếu cung ngắn | Phù hợp baseline đầu tiên |
| Pratt Circle Fit | Ổn định hơn algebraic least squares, giảm bias tốt hơn | Phức tạp hơn, vẫn cần xử lý outlier | Phù hợp cho lỗ tròn/cung tương đối sạch |
| Taubin Circle Fit | Cân bằng tốt giữa tốc độ và độ chính xác, giảm bias algebraic | Triển khai phức tạp hơn Least Squares | Rất phù hợp làm thuật toán chính |
| RANSAC Circle Fit | Chống outlier, bẩn, thiếu đoạn tốt | Cần tham số, có tính ngẫu nhiên, tốn thời gian hơn | Phù hợp làm bước lọc/inlier trước khi fit cuối |
| Geometric Least Squares | Tối ưu khoảng cách hình học thật tới circle | Chính xác cao nhưng cần iterative optimization | Phù hợp refine cuối nếu cần độ chính xác cao |

### Đề xuất thuật toán phù hợp nhất

Đề xuất cho Scan2CAD V21:

1. Dùng RANSAC Circle Fit để loại outlier khi contour bẩn hoặc lỗ bị nhiễu.
2. Dùng Taubin Circle Fit trên tập inliers để tính circle chính.
3. Nếu cần độ chính xác cao hơn, refine bằng Geometric Least Squares dựa trên khoảng cách từ điểm tới circle.
4. Tính residual và các chỉ số validation trước khi quyết định xuất `CIRCLE`.

Lý do chọn Taubin Circle Fit làm lõi:

1. Tốt hơn Least Squares đơn giản về bias.
2. Ổn định hơn khi contour không hoàn hảo.
3. Nhanh hơn tối ưu hình học iterative nếu dùng trực tiếp cho nhiều contour.
4. Phù hợp với bài toán lỗ cơ khí, nơi circle cần tâm và bán kính chính xác.

### Đánh giá residual

Với circle fit có tâm `(cx, cy)` và bán kính `r`, mỗi điểm contour `p_i` có sai số:

```text
e_i = abs(distance(p_i, center) - r)
```

Các chỉ số cần tính:

1. `mean_residual`: sai số trung bình.
2. `max_residual`: sai số lớn nhất.
3. `rmse_residual`: căn trung bình bình phương sai số.
4. `inlier_ratio`: tỷ lệ điểm có residual trong ngưỡng cho phép.
5. `radius_stability`: độ ổn định bán kính khi fit trên các đoạn con.
6. `center_stability`: độ ổn định tâm khi fit trên các đoạn con.

Chỉ xuất `CIRCLE` khi:

1. Residual thấp sau scale.
2. Inlier ratio đủ cao.
3. Tâm ổn định.
4. Bán kính ổn định.
5. Circle fit không che giấu sai lệch thật của lỗ.

## 8. Lỗ Méo

Lỗ méo là lỗ có contour gần tròn nhưng không phải hình tròn hoàn hảo.

Nguyên tắc:

1. Giữ nguyên contour thật.
2. Fit thêm circle tốt nhất.
3. Xuất cả dữ liệu thật và dữ liệu fit.

DXF output:

```text
Layer LoTrong
+
Layer DuongTron
```

Trong đó:

1. `LoTrong`: chứa contour thật của lỗ, có thể là polyline hoặc primitive tương ứng với biên thật.
2. `DuongTron`: chứa `CIRCLE` fit tốt nhất để người dùng kiểm tra tâm, bán kính và độ lệch.

Không được:

1. Xóa contour thật chỉ vì đã có circle fit.
2. Ép lỗ méo thành circle nếu việc đó làm mất dữ liệu thực tế.
3. Che giấu lỗi gia công hoặc lỗi ảnh bằng hình lý tưởng.

Đề xuất validation cho lỗ méo:

1. Nếu residual nhỏ: xuất circle fit và có thể đánh dấu độ tin cậy cao.
2. Nếu residual trung bình: vẫn xuất circle fit nhưng giữ contour thật rõ ràng.
3. Nếu residual lớn: giữ contour thật, circle fit chỉ nên dùng làm tham chiếu nếu người dùng cần.

## 9. Mechanical Interpretation

Mechanical Interpretation là tầng mới giúp Geometry Engine hiểu hình học như đối tượng cơ khí, không chỉ là pixel hoặc contour.

Geometry Engine phải hiểu:

1. Đâu là lỗ.
2. Đâu là biên ngoài.
3. Đâu là cạnh thẳng.
4. Đâu là cung.
5. Đâu là các đối tượng cơ khí có ý nghĩa.

Các nhãn đề xuất:

| Nhãn | Ý nghĩa |
| --- | --- |
| `outer_boundary` | Biên ngoài của phôi. |
| `inner_hole` | Lỗ trong hoặc vùng rỗng. |
| `straight_edge` | Cạnh thẳng có thể xuất `LINE`. |
| `circular_hole` | Lỗ tròn có thể xuất `CIRCLE`. |
| `deformed_hole` | Lỗ méo cần giữ contour thật và thêm circle fit. |
| `arc_edge` | Cạnh dạng cung có thể xuất `ARC`. |
| `freeform_edge` | Đường tự do cần giữ `POLYLINE`. |
| `scale_marker` | Đường tròn mốc scale do người dùng vẽ. |

Ý nghĩa của tầng này:

1. Giảm phụ thuộc vào quyết định pixel-level.
2. Giúp DXF có cấu trúc giống bản vẽ CAD hơn.
3. Cho phép validation theo từng loại đối tượng.
4. Giúp roadmap V21 nâng độ chính xác từng phần mà không phá V20.

Ví dụ quyết định:

1. Inner contour gần tròn, residual thấp, circularity cao → `circular_hole`.
2. Inner contour gần tròn nhưng residual lớn → `deformed_hole`.
3. Outer contour có đoạn dài residual line thấp → `straight_edge`.
4. Outer contour có đoạn cong radius ổn định → `arc_edge`.
5. Đoạn nhiễu hoặc tự do → `freeform_edge`.

## 10. Geometry Validation

Geometry Validation là tầng kiểm tra chất lượng primitive trước khi xuất DXF.

### Circularity

Circularity đo mức độ gần tròn của contour:

```text
circularity = 4π * area / perimeter²
```

Ý nghĩa:

1. Gần `1.0` nghĩa là contour gần tròn.
2. Thấp hơn nhiều nghĩa là contour méo, dài, răng cưa hoặc không phải circle.
3. Chỉ dùng circularity là chưa đủ; phải kết hợp residual circle fit.

### Radius Error

Radius error đo độ lệch bán kính giữa các điểm contour và bán kính fit.

Ý nghĩa:

1. Radius error thấp → lỗ/cung ổn định.
2. Radius error cao → lỗ méo hoặc fit sai.
3. Dùng để quyết định xuất `CIRCLE`, `ARC` hoặc giữ contour thật.

### Straightness

Straightness đo mức độ thẳng của một đoạn contour.

Có thể tính bằng khoảng cách vuông góc từ các điểm tới line fit:

1. Mean distance.
2. Max distance.
3. RMSE distance.

Ý nghĩa:

1. Straightness tốt → có thể xuất `LINE`.
2. Straightness kém → giữ `POLYLINE` hoặc thử nhận dạng cung.

### Angle Error

Angle error đo sai lệch góc giữa các đoạn line hoặc giữa hướng fit và hướng cục bộ.

Ý nghĩa:

1. Giúp phát hiện góc cơ khí.
2. Giúp tránh gộp hai cạnh khác hướng thành một line.
3. Giúp kiểm tra vuông góc/song song nếu sau này cần.

### Residual Error

Residual error là sai số còn lại sau khi fit primitive.

Áp dụng cho:

1. Line residual.
2. Circle residual.
3. Arc residual.
4. Polyline simplification residual.

Ý nghĩa:

1. Residual thấp → primitive fit đáng tin cậy.
2. Residual cao → giữ contour thật hoặc phân đoạn lại.
3. Residual phải được đánh giá sau scale sang mm, không chỉ theo pixel.

### Inlier Ratio

Inlier ratio là tỷ lệ điểm phù hợp với primitive trong ngưỡng sai số.

Ý nghĩa:

1. Inlier ratio cao → fit ổn định.
2. Inlier ratio thấp → contour có outlier, nhiễu hoặc primitive không phù hợp.
3. Rất hữu ích khi kết hợp RANSAC.

### Stability

Stability đo độ ổn định khi fit trên các đoạn con hoặc bootstrap nhiều lần.

Áp dụng cho:

1. Tâm circle.
2. Bán kính circle.
3. Hướng line.
4. Tâm/radius arc.

Ý nghĩa:

1. Primitive ổn định mới nên xuất CAD entity lý tưởng.
2. Nếu fit thay đổi mạnh theo tập điểm, dữ liệu chưa đủ tin cậy.

## 11. DXF Export

DXF Export nhận kết quả đã được Mechanical Interpretation và Geometry Validation kiểm tra.

Layer bắt buộc:

| Layer | Nội dung | Màu | Entity chính |
| --- | --- | --- | --- |
| `0` | Biên ngoài | Trắng | `LINE`, `ARC`, `POLYLINE` theo biên ngoài. |
| `LoTrong` | Contour thật của lỗ trong | Xanh lá | `POLYLINE`, hoặc primitive giữ đúng biên thật. |
| `DuongTron` | Circle fit chính xác nhất | Vàng | `CIRCLE`, có thể thêm `ARC` fit nếu cần. |
| `KichThuoc` | Kích thước và ghi chú kiểm tra | Đỏ | `TEXT`, `DIMENSION` nếu triển khai sau; `text height = 20`. |

Nguyên tắc xuất:

1. Biên ngoài xuất ở layer `0`.
2. Lỗ trong thật xuất ở layer `LoTrong`.
3. Circle fit của lỗ/cung tròn xuất ở layer `DuongTron`.
4. Kích thước, sai số, ghi chú audit xuất ở layer `KichThuoc`.
5. Không trộn contour thật và primitive fit vào cùng layer nếu làm khó kiểm tra.
6. Mọi tọa độ phải nằm trong hệ mm sau scale.

Đề xuất dữ liệu audit trong DXF:

1. Tâm circle fit.
2. Bán kính/đường kính.
3. Residual trung bình hoặc max residual.
4. Ghi chú đối tượng không đạt validation nếu cần.

## 12. Thứ Tự Ưu Tiên Triển Khai

### Priority 1: Circle Fitting

Ảnh hưởng lớn nhất đến mục tiêu sai số tâm lỗ `<= 0.2 mm`.

Việc cần làm:

1. Fit circle từ inner contours.
2. Dùng Taubin Circle Fit làm lõi.
3. Kết hợp RANSAC để loại outlier khi contour bẩn.
4. Tính residual, inlier ratio, center stability.
5. Xuất contour thật ở `LoTrong` và circle fit ở `DuongTron`.

### Priority 2: Line Detection

Ảnh hưởng lớn đến sai số cạnh, kích thước ngoài và số lượng entity DXF.

Việc cần làm:

1. Phân đoạn contour bằng Douglas-Peucker.
2. Fit line bằng Least Squares.
3. Dùng RANSAC khi cạnh bị nhiễu.
4. Chỉ xuất `LINE` khi straightness đạt yêu cầu.

### Priority 3: Arc Detection

Giúp các cạnh cong/cung tròn chính xác hơn polyline.

Việc cần làm:

1. Tách đoạn cong bằng curvature.
2. Fit circle trên đoạn cung.
3. Kiểm tra radius stability và residual.
4. Xuất `ARC` khi đạt validation.

### Priority 4: Geometry Validation

Đảm bảo mọi primitive xuất ra đều có căn cứ hình học.

Việc cần làm:

1. Chuẩn hóa các chỉ số circularity, radius error, straightness, angle error, residual error.
2. Đánh giá sau scale sang mm.
3. Ghi lại kết quả validation để audit DXF.

### Priority 5: Mechanical Interpretation

Giúp hệ thống hiểu bản vẽ như đối tượng cơ khí thay vì chuỗi pixel.

Việc cần làm:

1. Gán nhãn outer boundary, inner hole, circular hole, deformed hole, straight edge, arc edge.
2. Quyết định layer DXF dựa trên nhãn.
3. Chuẩn bị nền tảng cho kiểm thử tự động và audit kỹ thuật.

## 13. Đề Xuất Kiến Trúc Dữ Liệu Thuật Toán

Đây là gợi ý thiết kế dữ liệu cho giai đoạn refactor sau này, không phải yêu cầu sửa code ngay.

```text
Contour
  - points
  - hierarchy
  - area
  - perimeter
  - bounding_box
  - source: outer | inner

PrimitiveCandidate
  - type: line | arc | circle | polyline
  - source_contour_id
  - points_used
  - parameters
  - residual
  - validation_metrics

MechanicalFeature
  - role: outer_boundary | inner_hole | circular_hole | deformed_hole | straight_edge | arc_edge
  - true_geometry
  - fitted_geometry
  - layer
  - confidence

DXFEntityPlan
  - entity_type
  - layer
  - geometry
  - color
  - audit_note
```

Nguyên tắc dữ liệu:

1. Luôn giữ contour thật.
2. Primitive fit là dữ liệu bổ sung.
3. Validation quyết định primitive có được xuất như entity CAD lý tưởng hay không.
4. DXF export chỉ nhận dữ liệu đã được phân loại và kiểm tra.

## 14. Kết Luận Thiết Kế

Geometry Engine V21 nên được xây dựng quanh fit hình học trên contour, không dựa vào AI để quyết định CAD entity. AI chỉ làm sạch ảnh. Hình học cuối cùng phải do các thuật toán Computer Vision, Computational Geometry và CAD validation quyết định.

Ưu tiên đầu tiên là circle fitting vì nó tác động trực tiếp đến sai số tâm lỗ. Sau đó mới mở rộng sang line detection, arc detection, validation và mechanical interpretation. Cách làm này cho phép V21 nâng độ chính xác từng bước, giữ V20 làm baseline và tránh phá quy trình đang chạy ổn định.
