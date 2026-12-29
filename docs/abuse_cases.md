# Abuse case — SafeSubmit

Dạng: *Kẻ tấn công X làm Y để đạt Z* (tài sản bị ảnh hưởng ghi trong ngoặc).

| ID | Abuse case | Tài sản | Lỗi v0 | Yêu cầu chặn |
|---|---|---|---|---|
| AC01 | Sinh viên gian lận gửi `' OR '1'='1' --` ở đăng nhập để vào tài khoản giáo viên (tài khoản, điểm) | users | V01 | SR01 |
| AC02 | Sinh viên tò mò nhúng `<script>` vào ghi chú để đọc phiên giáo viên khi chấm (phiên, điểm) | phiên | V02 | SR02 |
| AC03 | Sinh viên đổi `/submission/<id>` sang bài của bạn để đọc bài nộp (bài nộp) | bài nộp | V05 | SR03 |
| AC04 | Giáo viên khác lớp dùng form chấm được gắn sẵn trong trang khác (CSRF) để đổi điểm (điểm) | điểm | V06 | SR07 |
| AC05 | Kẻ ẩn danh dò mật khẩu bằng vòng lặp đăng nhập để chiếm tài khoản (tài khoản) | users | V03, V11 | SR05, SR06 |
| AC06 | Sinh viên gửi tệp `../../app.py` hoặc `shell.exe` đổi tên `.pdf` để ghi đè mã nguồn/chạy mã (máy chủ) | hệ tệp | V04, V13 | SR09 |
| AC07 | Hai yêu cầu nộp song song vượt giới hạn 3 lần (công bằng) | bài nộp | V07, V12 | SR10 |
| AC08 | Giáo viên nhập sao lưu chứa pickle độc để thực thi mã trên máy chủ (máy chủ) | máy chủ | V08 | SR12 |
| AC09 | Sinh viên đặt điểm `NaN` hoặc `1e999` để làm hỏng bảng điểm và thống kê (điểm) | điểm | V09 | SR11 |
| AC10 | Sinh viên đặt tên `=HYPERLINK(...)` để khi giáo viên mở CSV, máy giáo viên gửi dữ liệu ra ngoài (máy giáo viên) | CSV | V14 | SR13 |
| AC11 | Kẻ ẩn danh gửi `{user.__init__.__globals__[app].secret_key}` vào `/notify` để đọc khóa phiên (khóa) | khóa | V16 | SR04, SR14 |
| AC12 | Kẻ tấn công gặp trang lỗi `debug=True` để đọc traceback và mã nguồn (cấu hình) | cấu hình | V10 | SR14 |
