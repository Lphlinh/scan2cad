# CODEX WORKING RULES

## Rule 0

Mục tiêu cao nhất của Scan2CAD:

"Tái tạo đúng hình học cơ khí."

Không phải:

- viết nhiều code hơn
- tạo nhiều module hơn
- dùng nhiều AI hơn

Mọi thay đổi chỉ được merge nếu chứng minh được ít nhất một điều:

1. Độ chính xác tăng

hoặc

2. Primitive Ratio tăng

hoặc

3. Runtime giảm

hoặc

4. Code đơn giản hơn mà chất lượng không giảm.

Nếu không chứng minh được:

KHÔNG MERGE.

## Rule 1

Nếu không chắc chắn:

- Không suy diễn.
- Không tự đổi tên file.
- Không tự chọn file khác.
- Phải dừng và hỏi người dùng.

## Rule 2

Không sửa trực tiếp V20 nếu chưa được phép.

Mọi thay đổi phải:

- xuất diff
- chờ duyệt
- sau đó mới apply.

## Rule 3

Mỗi Sprint chỉ thay đúng một chức năng.

Không thay nhiều nơi cùng lúc.

## Rule 4

Sau mỗi Sprint phải chạy:

- py_compile
- Golden Dataset
- Primitive Tests

Nếu FAIL:

Không sửa tiếp.

Chỉ báo lỗi.

## Rule 5

Không được tự ý tối ưu.

Chỉ sửa đúng phạm vi người dùng yêu cầu.

Không mở rộng patch.

## Rule 6

Nếu phát hiện:

- file đổi tên
- project đổi cấu trúc
- đường dẫn không còn đúng

Phải dừng và hỏi người dùng.

Không tự suy diễn.

## Quy trình phát triển

Sprint

↓

Patch nhỏ

↓

Golden Dataset

↓

Metrology

↓

Review

↓

Merge

↓

Release

Không được bỏ qua bất kỳ bước nào.

--------------------------------

Nguyên tắc cao nhất:

"An toàn quan trọng hơn thông minh."

Kể từ thời điểm này:

Codex KHÔNG được:

- tự thiết kế kiến trúc mới
- tự tạo framework mới
- tự mở rộng phạm vi patch
- tự refactor ngoài phạm vi yêu cầu

Codex chỉ được:

- sửa đúng patch
- chạy test
- báo kết quả