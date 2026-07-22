# V20 INTEGRATION MAP

Tài liệu này chỉ lập bản đồ tích hợp giữa V20 và V21. Không yêu cầu sửa code V20, không refactor và không thay thế ngay trong Sprint 1.

## Bảng map chức năng

| STT | Chức năng V20 | Vị trí trong code | Module V21 thay thế | Mức sẵn sàng |
|-----|---------------|-------------------|---------------------|--------------|
| 1 | Khởi động app và vòng lặp xử lý | `main()` dòng 377-421 | Chưa thay | KEEP V20 |
| 2 | Đọc config, `LICENSE_KEY`, `MACHINE_TOKEN`, `PROMPT` | `main()` dòng 390-411 | Chưa thay | KEEP V20 |
| 3 | Kiểm tra license và `MACHINE_TOKEN` | `get_hardware_serial()` dòng 44, `check_license()` dòng 57 | Chưa thay | KEEP V20 |
| 4 | GUI chọn ảnh đầu vào | `process_single_image()` dòng 228-229 | Chưa thay | KEEP V20 |
| 5 | Kiểm tra đường dẫn tiếng Việt | `check_vietnamese_path()` dòng 123, `process_single_image()` dòng 232-235 | Chưa thay | KEEP V20 |
| 6 | Gọi Cloud Run cập nhật license | `process_single_image()` dòng 240-248 | Chưa thay | KEEP V20 |
| 7 | Gọi Cloud Run làm sạch ảnh | `process_single_image()` dòng 249-259 | Chưa thay | KEEP V20 |
| 8 | Nhận ảnh clean và lưu `cleaned.png` | `process_single_image()` dòng 261-267 | `PipelineV21.load_cleaned_image()` | NOT READY |
| 9 | Convert ảnh clean sang OpenCV BGR | `process_single_image()` dòng 267-268 | `PipelineV21.load_cleaned_image()` | NOT READY |
| 10 | Nhận diện vòng tròn phục vụ UI chọn scale | `detect_circles_for_ui()` dòng 148-168 | `geometry.circle_detector` hoặc `PipelineV21.detect_circles()` | READY |
| 11 | Người dùng chọn 2 vòng tròn mốc | `get_scale_from_circles()` dòng 170-226 | Chưa thay | KEEP V20 |
| 12 | Tính hệ số scale từ 2 tâm | `get_scale_from_circles()` dòng 216-224 | `geometry.scale.compute_scale()` | READY |
| 13 | Convert grayscale và đảo nền theo góc ảnh | `process_single_image()` dòng 282-287 | `PipelineV21.extract_contours()` | NOT READY |
| 14 | Threshold binary | `process_single_image()` dòng 288 | `PipelineV21.extract_contours()` | NOT READY |
| 15 | Padding ảnh trước khi vector hóa | `process_single_image()` dòng 289-290 | `PipelineV21.extract_contours()` hoặc bước tiền xử lý riêng | NOT READY |
| 16 | `findContours` cho outer/inner contour | `process_single_image()` dòng 292 | `PipelineV21.extract_contours()` | NOT READY |
| 17 | Tách outer contour và inner contour bằng hierarchy | `process_single_image()` dòng 294-303 | `geometry.contour_analyzer` + `PipelineV21.extract_contours()` | PARTIAL |
| 18 | Phát hiện lỗ tròn bằng circularity + `minEnclosingCircle` | `process_single_image()` dòng 304-314 | `geometry.circle_detector.fit_circle_ransac()` | READY |
| 19 | Tạo mask outer/inner để đưa vào Potrace | `process_single_image()` dòng 295-303, 323-329 | Chưa thay | NOT READY |
| 20 | Potrace vector hóa outer/inner mask | `process_single_image()` dòng 321-329 | Chưa thay, chỉ fallback sau này | NOT READY |
| 21 | Tạo DXF R2010 và layer V20 | `process_single_image()` dòng 331-333 | `dxf.geometry_exporter.export_geometry_to_dxf()` | PARTIAL |
| 22 | Import DXF tạm từ Potrace | `process_single_image()` dòng 335-338 | Chưa thay | NOT READY |
| 23 | Scale toàn bộ entity DXF theo `scale_val` | `process_single_image()` dòng 341-345 | `geometry.scale.transform_geometry_result()` | READY |
| 24 | Xuất tâm và vòng tròn lỗ vào DXF | `process_single_image()` dòng 348-353 | `geometry.geometry_result` + `dxf.geometry_exporter` | PARTIAL |
| 25 | Lưu DXF cuối | `process_single_image()` dòng 354 | `PipelineV21.export_dxf()` | PARTIAL |
| 26 | Dọn file tạm Potrace | `process_single_image()` dòng 356-360 | Chưa thay | KEEP V20 cho tới khi bỏ Potrace |
| 27 | Thông báo kết quả bằng GUI | `process_single_image()` dòng 364-371 | Chưa thay | KEEP V20 |
| 28 | Xử lý lỗi bằng messagebox | `process_single_image()` dòng 373-375 | Chưa thay | KEEP V20 |

## Nhận xét tích hợp Sprint 1

- V20 vẫn giữ vai trò baseline: GUI, License, `MACHINE_TOKEN`, Cloud Run URL và flow xuất DXF hiện tại không được đụng tới.
- V21 đã sẵn sàng ở các phần hình học độc lập: circle fitting, line splitting, scale transform, `GeometryResult` và DXF exporter thử nghiệm.
- `PipelineV21.load_cleaned_image()` và `PipelineV21.extract_contours()` hiện mới là stub, nên chưa thể cắm thẳng vào `process_single_image()`.
- Potrace vẫn là phần V20 đang tạo vector chính, chưa có module V21 thay thế hoàn chỉnh cho outer contour, inner contour, line, arc và polyline export.
- `dxf.geometry_exporter` hiện mới xuất `CircleEntity` PASS, vì vậy DXF export V21 vẫn là `PARTIAL`.

## KPI tích hợp V21

Mỗi Sprint phải đo các KPI sau trước khi giữ thay đổi:

| KPI | Ý nghĩa | Điều kiện giữ thay đổi |
|-----|---------|------------------------|
| Accuracy | Sai số kích thước, sai số tâm circle, residual hình học | Không tăng sai số so với V20; circle center error <= 0.2 mm khi có ground truth; residual <= 1.0 cho circle PASS |
| Primitive Ratio | Tỷ lệ entity CAD primitive trên tổng entity hình học | Phải tăng hoặc ít nhất không giảm nếu Sprint đó có tác động tới primitive |
| Entity Count | Tổng số entity DXF sinh ra | Không tăng entity vô ích; ưu tiên giảm entity nếu không làm sai kích thước |
| Runtime | Thời gian xử lý ảnh và xuất DXF | Không tăng đáng kể so với V20 baseline |
| Rollback Condition | Điều kiện hoàn tác Sprint | Rollback ngay nếu tăng sai số, làm hỏng V20, giảm circle đúng, mất dữ liệu hình học, hoặc DXF không mở được |

## Primitive Ratio

`Primitive Ratio` đo mức độ CAD thật của DXF:

```text
Primitive Ratio =
(Số LINE + Số ARC + Số CIRCLE)
/
Tổng số entity hình học
```

Ví dụ V20:

```text
Circle: 8%
Line: 0%
Arc: 0%
Polyline: 92%
```

Ví dụ V21 mục tiêu:

```text
Circle: 25%
Line: 40%
Arc: 15%
Polyline: 20%
```

Mục tiêu của V21 là tăng `Primitive Ratio` và giảm `Polyline Ratio`, nhưng không được làm tăng sai số. Polyline chỉ được dùng khi hình học không thể biểu diễn chính xác bằng LINE, ARC hoặc CIRCLE.

## Roadmap tích hợp theo giá trị người dùng

Roadmap này ưu tiên phần mang lại giá trị trực tiếp cho người dùng trước: circle trong DXF chính xác hơn, scale ổn định hơn, sau đó mới mở rộng sang UI, `GeometryResult`, DXF exporter, line primitive và Potrace fallback.

| Sprint | Mục tiêu | Thay đổi chính | Module sử dụng | Accuracy | Primitive Ratio | Entity Count | Runtime | Rollback Condition | Rủi ro |
|--------|----------|----------------|----------------|----------|-----------------|--------------|---------|--------------------|--------|
| Sprint 2 | Thay thuật toán tạo CIRCLE trong DXF | Chỉ thay `cv2.minEnclosingCircle()` ở đoạn xuất circle DXF bằng `fit_circle_ransac() -> CircleEntity -> DXF Circle`; không thay GUI; không thay `detect_circles_for_ui()` | `geometry.circle_detector.fit_circle_ransac`, `geometry.geometry_result.CircleEntity` | Sai số tâm <= 0.2 mm; residual <= 1.0; Golden Dataset PASS | Circle primitive đúng phải tăng hoặc không giảm | Không giảm số circle đúng; không thêm circle sai | Không tăng đáng kể so với V20 | Rollback nếu mất circle đúng, tâm lệch tăng, residual > 1.0 trên circle chuẩn, hoặc DXF lỗi | LOW |
| Sprint 3 | Thay Scale Engine | Thay phần tính scale trong `get_scale_from_circles()` bằng `geometry.scale`; vẫn giữ UI chọn 2 circle của V20 | `geometry.scale.compute_scale`, `geometry.scale.transform_geometry_result` | `mm_per_pixel` đúng; scale không tăng sai số kích thước | Không bắt buộc tăng, nhưng không được làm giảm primitive đã có | Entity count không đổi hoặc giảm nếu loại bỏ scale sai | Không tăng đáng kể | Rollback nếu kích thước DXF lệch tăng, marker distance sai, hoặc tọa độ bị scale nhầm | LOW |
| Sprint 4 | Thay `detect_circles_for_ui()` | UI chọn mốc dùng chung thuật toán fit circle của Sprint 2 | `geometry.circle_detector.fit_circle_ransac`, `geometry.contour_analyzer` | Người dùng vẫn chọn được 2 circle mốc; không giảm khả năng nhận marker | Không bắt buộc tăng, vì đây là UI detection | Không ảnh hưởng DXF entity count | UI không chậm rõ rệt | Rollback nếu UI không tìm đủ marker, chọn tâm khó hơn, hoặc flow scale bị hỏng | MEDIUM |
| Sprint 5 | Đưa `GeometryResult` vào luồng trung gian | Gom circle/line/arc đã detect vào `GeometryResult` trước khi xuất | `geometry.geometry_result.GeometryResult` | Không thay đổi sai số so với Sprint trước | Không bắt buộc tăng, nhưng tạo nền để đo primitive rõ ràng | Entity count không tăng bất thường | Không tăng đáng kể | Rollback nếu mất entity, metadata sai, hoặc DXF sau đó không tái tạo được kết quả Sprint trước | MEDIUM |
| Sprint 6 | Thay DXF Exporter từng phần | Xuất CIRCLE PASS qua exporter V21; các phần chưa sẵn sàng vẫn giữ V20/Potrace | `dxf.geometry_exporter.export_geometry_to_dxf` | DXF mở được; circle giữ đúng tâm/radius sau scale | Circle primitive ratio tăng rõ | Không tăng entity vô ích; không mất dữ liệu V20 đang có | Không tăng đáng kể | Rollback nếu DXF thiếu contour, sai layer, sai scale, hoặc không mở được | MEDIUM-HIGH |
| Sprint 7 | Thêm Line Primitive | Chuyển các cạnh đủ điều kiện từ polyline sang LINE | `geometry.line_detector.split_polyline_to_lines`, `geometry.geometry_result.LineEntity` | Line residual <= 1.0; max deviation <= 2.0; không làm sai kích thước > 1 mm | Line primitive ratio tăng; polyline ratio giảm | Tổng entity nên giảm hoặc không tăng vô ích | Không tăng đáng kể | Rollback nếu cạnh cong bị nhận nhầm LINE, mất chi tiết biên, hoặc sai kích thước | HIGH |
| Sprint 8 | Potrace chỉ còn là fallback | Dùng primitive CAD làm đường chính; Potrace chỉ dùng cho contour không nhận dạng được | `PipelineV21`, `geometry.contour_analyzer`, `dxf.geometry_exporter`; Potrace fallback | Không tăng sai số; không mất lỗ nhỏ; không mất biên ngoài | Primitive ratio tăng mạnh; polyline ratio giảm mạnh | Entity count giảm nhưng không mất dữ liệu hình học | Có thể tăng nhẹ nhưng phải chấp nhận được | Rollback nếu mất dữ liệu thực tế, sai biên ngoài, sai lỗ trong, hoặc DXF kém hơn V20 | HIGH |

## Nguyên tắc phát triển V21

1. Mỗi Sprint chỉ thay đúng một chức năng.
2. Sau mỗi Sprint phải chạy toàn bộ Golden Dataset.
3. Nếu tăng sai số: rollback ngay Sprint đó.
4. Không chấp nhận tối ưu làm đẹp hình nhưng làm sai kích thước.
5. Ưu tiên Primitive CAD. Polyline chỉ là lựa chọn cuối cùng.