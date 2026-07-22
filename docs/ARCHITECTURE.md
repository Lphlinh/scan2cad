# ARCHITECTURE

## 1. Tổng quan pipeline hiện tại

File chạy chính hiện tại là `V20-scale-CloudRun-Thay.py`. Đây là bản V20 đang gom toàn bộ luồng vận hành trong một file: kiểm tra license, đọc config, GUI, gọi Cloud Run, xử lý ảnh bằng OpenCV, vector hóa bằng `potrace.exe` và xuất DXF bằng `ezdxf`.

Pipeline hiện tại:

1. Khởi động app bằng `main()`.
2. Tạo Tkinter root ẩn, đặt cửa sổ luôn ở trên.
3. Tự động tìm file `config*.json` trong cùng thư mục với chương trình.
4. Đọc `LICENSE_KEY`, `PROMPT`, `MACHINE_TOKEN` từ config.
5. Lấy mã máy hiện tại bằng PowerShell và kiểm tra license bằng `MACHINE_TOKEN`.
6. Mở hộp thoại chọn ảnh phôi.
7. Kiểm tra đường dẫn ảnh không có tiếng Việt có dấu.
8. Gọi Cloud Run để cập nhật license và gửi ảnh lên endpoint `/scan/`.
9. Nhận ảnh đã làm sạch từ Cloud Run, lưu thành file PNG cạnh ảnh gốc.
10. Dùng OpenCV nhận diện vòng tròn để người dùng có thể scale theo 2 tâm mốc.
11. Threshold ảnh sạch, tách contour ngoài và contour trong.
12. Xuất mask ra BMP tạm, gọi `potrace.exe` để vector hóa thành DXF tạm.
13. Dùng `ezdxf` tạo file DXF mới, import DXF tạm, gán layer, scale nếu có.
14. Chèn tâm/circle của các lỗ trong vào layer riêng.
15. Lưu DXF cuối, xóa file tạm, thông báo kết quả.

## 2. Sơ đồ luồng xử lý

```mermaid
flowchart TD
    A["Mở app"] --> B["main(): tạo Tk root ẩn"]
    B --> C["Tìm config*.json trong application_path"]
    C --> D["Đọc LICENSE_KEY, PROMPT, MACHINE_TOKEN"]
    D --> E["get_hardware_serial(): lấy mainboard + disk serial"]
    E --> F["check_license(): giải mã MACHINE_TOKEN và đối chiếu"]
    F --> G["Vòng lặp xử lý ảnh"]
    G --> H["filedialog.askopenfilename(): chọn ảnh phôi"]
    H --> I["check_vietnamese_path(): chặn đường dẫn có dấu"]
    I --> J["GET Cloud Run /cap-nhat-danh-sach-mat-khau-123456"]
    J --> K["POST Cloud Run /scan/ với file, license_key, prompt_text"]
    K --> L["Nhận ảnh sạch response.content"]
    L --> M["save_pil_image(): lưu PNG ảnh sạch"]
    M --> N["detect_circles_for_ui(): tìm vòng tròn"]
    N --> O["get_scale_from_circles(): chọn 2 tâm và nhập khoảng cách mm"]
    O --> P["Threshold, padding, findContours RETR_CCOMP"]
    P --> Q["Tách outer_mask và inner_mask"]
    Q --> R["Ghi BMP tạm"]
    R --> S["potrace.exe -b dxf tạo DXF tạm"]
    S --> T["ezdxf tạo DXF R2010 và import entity"]
    T --> U["Gán layer 01_DUONG_CAT, scale entity nếu có"]
    U --> V["Thêm tâm/circle lỗ vào layer 03_TAM_PHOI"]
    V --> W["saveas(): lưu DXF cuối"]
    W --> X["Xóa file tạm và thông báo kết quả"]
```

## 3. Hàm/class chính và vai trò

| Thành phần | Vai trò |
| --- | --- |
| `SECRET_KEY` | Khóa Fernet dùng để giải mã `MACHINE_TOKEN`. Đây là vùng nhạy cảm của license. |
| `application_path` | Thư mục chạy app. Khi build exe thì lấy theo `sys.executable`, khi chạy Python thì lấy theo `__file__`. |
| `get_hardware_serial()` | Gọi PowerShell lấy serial mainboard và danh sách serial ổ cứng, sau đó ghép thành danh sách mã máy. |
| `check_license(current_serials, machine_token_str)` | Cho phép máy master, kiểm tra `MACHINE_TOKEN`, giải mã bằng Fernet và đối chiếu với mã máy hiện tại. Lỗi license sẽ hiện messagebox và thoát app. |
| `ProgressWindow` | Cửa sổ Tkinter hiện trạng thái xử lý, khóa nút đóng cửa sổ trong khi app đang chạy tác vụ. |
| `check_vietnamese_path(path_str)` | Kiểm tra đường dẫn có ký tự tiếng Việt có dấu; nếu có thì dừng xử lý ảnh đó. |
| `normalize_to_pil(img_obj)` | Chuyển nhiều kiểu dữ liệu ảnh về `PIL.Image.Image`, hỗ trợ PIL image, object có `_pil_image`/`image`, bytes/bytearray. |
| `save_pil_image(img_obj, out_path)` | Lưu ảnh PIL ra đĩa; JPG/JPEG được convert RGB và lưu quality 95. |
| `detect_circles_for_ui(img_bgr)` | Dùng OpenCV grayscale, đảo màu nếu nền sáng, threshold và contour để tìm các vòng tròn gần đúng cho UI scale. |
| `get_scale_from_circles(cv2_img, detected_circles)` | Hiện cửa sổ OpenCV, cho người dùng click gần tâm 2 vòng tròn để snap, nhập khoảng cách thật bằng mm và tính `scale_factor = real_mm / px_dist`. |
| `process_single_image(root, license_key, prompt_text)` | Luồng xử lý một ảnh: chọn file, gọi Cloud Run, lưu ảnh sạch, scale, vector hóa, xuất DXF, xóa file tạm và hiện kết quả. |
| `main()` | Điểm vào app: set DPI, tạo Tk root, đọc config, kiểm tra license, lặp xử lý nhiều phôi và delay 15 giây giữa các lần gọi API. |

## 4. Dữ liệu đầu vào/đầu ra chính

### Đầu vào

| Dữ liệu | Nguồn | Ghi chú |
| --- | --- | --- |
| Ảnh phôi | Người dùng chọn qua `filedialog.askopenfilename()` | Hỗ trợ `*.jpg`, `*.jpeg`, `*.png`, `*.webp`, `*.bmp`. |
| Config JSON | File `config*.json` trong `application_path` | App lấy file đầu tiên tìm thấy bằng `glob.glob()`. |
| `LICENSE_KEY` | Config JSON | Gửi lên Cloud Run trong form data. |
| `PROMPT` | Config JSON | Gửi lên Cloud Run trong form data là `prompt_text`. |
| `MACHINE_TOKEN` | Config JSON | Dùng để kiểm tra bản quyền cục bộ. |
| Serial phần cứng | PowerShell local | Mainboard serial + từng disk serial. |
| Khoảng cách scale thực tế | Người dùng nhập qua `simpledialog.askfloat()` | Chỉ dùng khi người dùng chọn scale theo 2 tâm vòng tròn. |

### Đầu ra

| Dữ liệu | Nơi tạo | Ghi chú |
| --- | --- | --- |
| Ảnh đã làm sạch `.png` | Cùng thư mục với ảnh gốc | Tên dạng `{stem}_{ddMM_HHMMSS}.png`. |
| DXF cuối `.dxf` | Cùng thư mục với ảnh đã làm sạch | Tên theo stem của ảnh đã làm sạch. |
| DXF/BMP tạm | Cùng thư mục với ảnh đã làm sạch | `t_out.bmp`, `t_in.bmp`, `t_out.dxf`, `t_in.dxf`; sẽ bị xóa sau khi xuất xong. |
| Layer `01_DUONG_CAT` | File DXF cuối | Chứa entity cắt được import từ potrace, màu 4. |
| Layer `03_TAM_PHOI` | File DXF cuối | Chứa point và circle của các lỗ/tâm phôi, màu 1. |

## 5. Phụ thuộc kỹ thuật

| Phụ thuộc | Vai trò trong V20 |
| --- | --- |
| OpenCV (`cv2`) | Đọc/xử lý ảnh dạng matrix BGR/gray, threshold, đảo màu, padding, tìm contour, tính contour area/perimeter, vẽ UI chọn tâm, ghi BMP tạm. |
| PIL (`PIL.Image`) | Chuẩn hóa và lưu ảnh nhận từ Cloud Run, đặc biệt khi response là bytes. |
| `requests` | Gọi Cloud Run bằng HTTP GET/POST, gửi ảnh, `license_key`, `prompt_text`, nhận ảnh sạch. |
| `potrace.exe` | Vector hóa BMP mask thành DXF tạm với tham số `-b dxf -a 1 -O 0.2`. |
| `ezdxf` | Tạo DXF R2010, tạo layer, đọc DXF tạm, import modelspace, scale entity, thêm point/circle, lưu DXF cuối. |
| `tkinter` | GUI hộp thoại chọn file, messagebox, prompt nhập scale, cửa sổ progress. |
| Cloud Run API | Xử lý AI/làm sạch ảnh trên server. Base URL hiện tại là `https://scan2cad-api-524769715062.asia-southeast1.run.app`. |

Phụ thuộc phụ đang được dùng: `numpy`, `os`, `sys`, `subprocess`, `ctypes`, `io`, `json`, `traceback`, `time`, `math`, `glob`, `pathlib.Path`, `datetime`, `cryptography.fernet.Fernet`.

## 6. Điểm tuyệt đối không được đụng tới trong giai đoạn đầu V21

1. License:
   - Không sửa `SECRET_KEY`.
   - Không sửa `MASTER_IDS`.
   - Không thay đổi cách `get_hardware_serial()` lấy serial.
   - Không thay đổi logic `check_license()` khi chưa có kế hoạch migration và test license riêng.
2. `MACHINE_TOKEN`:
   - Không đổi tên field trong config.
   - Không đổi cách giải mã hoặc đối chiếu với hardware serial.
3. Cloud Run URL:
   - Không đổi `cloud_run_base_url`.
   - Không đổi endpoint `/cap-nhat-danh-sach-mat-khau-123456`.
   - Không đổi endpoint `/scan/`.
   - Không đổi tên form data `license_key` và `prompt_text`.
4. GUI hiện có:
   - Không thay đổi flow Tkinter chọn file, messagebox, progress window, hộp thoại scale.
   - Không thay đổi trải nghiệm click 2 tâm vòng tròn khi scale.
5. Quy trình xuất DXF đang chạy được:
   - Không đổi pipeline threshold -> contour -> mask -> potrace -> ezdxf.
   - Không đổi layer `01_DUONG_CAT` và `03_TAM_PHOI`.
   - Không đổi tham số potrace khi chưa có bộ test so sánh DXF.
   - Không đổi công thức scale/tọa độ khi chưa có mẫu test kỹ thuật.

## 7. Các điểm có thể ảnh hưởng đến độ chính xác DXF

| Khu vực | Ảnh hưởng |
| --- | --- |
| Chất lượng ảnh đầu vào | Ảnh mờ, nghiêng, bóng, nền không đều hoặc vật thể không tương phản sẽ làm Cloud Run và threshold khó ra biên đúng. |
| Prompt gửi lên Cloud Run | `PROMPT` trong config ảnh hưởng trực tiếp cách AI làm sạch ảnh và giữ/bỏ chi tiết hình học. |
| Kết quả ảnh sạch từ Cloud Run | Nếu server làm mất góc, bo mất cạnh, làm dày/mỏng nét, DXF sẽ sai ngay từ nguồn. |
| Quyết định đảo màu bằng 4 góc ảnh | Logic `sum(corners) > 255 * 2` giả định nền sáng/nền tối theo 4 góc; ảnh có góc bất thường có thể bị đảo màu sai. |
| Ngưỡng threshold 127 | Ngưỡng cố định có thể không phù hợp mọi ảnh, gây đứt nét, dính nét hoặc mất lỗ nhỏ. |
| Padding `offset = 50` | Padding ảnh hưởng tọa độ contour và tọa độ tâm lỗ trong DXF. |
| `cv2.RETR_CCOMP` | Phân cấp contour quyết định contour nào là ngoài/trong; hình phức tạp có thể bị phân loại sai. |
| Tiêu chí nhận diện vòng tròn | Area, circularity và `minEnclosingCircle` ảnh hưởng việc tìm tâm scale và tâm lỗ. |
| Click scale của người dùng | Chọn sai 2 tâm hoặc nhập sai khoảng cách mm sẽ scale sai toàn bộ DXF. |
| Tham số potrace `-a 1 -O 0.2` | Ảnh hưởng độ mượt, độ bám biên và mức đơn giản hóa đường vector. |
| Import và scale entity bằng ezdxf | Mọi entity import từ potrace được gán layer và scale; nếu DXF tạm có entity bất thường thì DXF cuối bị ảnh hưởng. |
| Chuyển hệ tọa độ Y | Tâm lỗ dùng `cad_y = (img_height_padded - cy) * scale_val`; sai lệch padding/height sẽ làm lệch vị trí tâm. |
| Xóa file tạm | Nếu lỗi trước bước cleanup, file tạm có thể còn lại và gây nhầm lẫn khi audit thủ công. |