# Yêu cầu bảo mật (SR) — SafeSubmit

## 1. Tài sản, CIA, tác nhân, bề mặt

| Tài sản | C | I | A | Ghi chú |
|---|---|---|---|---|
| Mật khẩu (băm) | Cao | Cao | — | bảng `users.pw` |
| Bài nộp (tệp + ghi chú) | Cao | Trung | Trung | thư mục `uploads/`, bảng `submissions` |
| Điểm, nhận xét | Trung | Cao | Thấp | bảng `submissions.score/feedback` |
| Khóa phiên (`SS_SECRET_KEY`) | Cao | Cao | — | biến môi trường |
| Nhật ký audit | Trung | Cao | — | bảng `audit` |
| Sao lưu JSON / CSV xuất | Cao | Trung | — | `/backup`, `/export` |

**Tác nhân:** sinh viên gian lận (đọc bài người khác, nộp quá 3 lần); sinh viên tò mò (thử SQLi/XSS); giáo viên khác lớp; kẻ ẩn danh trên mạng LAN; quản trị viên sai thao tác; chuỗi cung ứng (thư viện phụ thuộc).

**Bề mặt tấn công (v0):** `/register`, `/login`, `/submit/<aid>`, `/submission/<id>`, `/grade/<id>`, `/download`, `/search`, `/export`, `/import`, `/notify`; tệp tải lên; tham số `name` của tải về; tên tệp; JSON/pickle sao lưu; thư viện Flask.

## 2. Yêu cầu bảo mật (kiểm chứng được)

| Mã | Yêu cầu | Kiểm chứng |
|---|---|---|
| SR01 | Mọi truy vấn SQL dùng tham số; từ khóa tìm kiếm LIKE được escape | `test_lab4_injection` |
| SR02 | Mọi nội dung người dùng được HTML-escape; không có `unsafe-inline` trong CSP | `test_v02_*`, `test_security_headers_present` |
| SR03 | Tải tệp của người khác trả **404** (không lộ tồn tại) | `test_access_matrix` (`/download/{other}`) |
| SR04 | Thiếu vai trò trả **403**; chưa đăng nhập trả **401** | `test_access_matrix`, `test_anonymous_gets_401_everywhere` |
| SR05 | Mật khẩu ≥ 12 ký tự, ≤ 128, không nằm trong danh sách phổ biến; băm scrypt | `test_v03_*` |
| SR06 | Đăng nhập thất bại trả thông báo chung; khóa 600 s sau 5 lần sai | `test_login_error_is_generic`, `test_login_throttled_after_failures` |
| SR07 | Mọi POST có token CSRF; thiếu → 400 | `test_v06_post_without_csrf_rejected` |
| SR08 | Cookie phiên HttpOnly/Secure/SameSite; khóa ≥ 32 ký tự từ môi trường | `test_v11_*` |
| SR09 | Tên tệp lưu do máy chủ sinh; chỉ chấp nhận `.pdf .zip .txt .py` có chữ ký đúng; ≤ 5 MiB | `test_v13_*` |
| SR10 | Mỗi sinh viên tối đa 3 bài nộp mỗi bài tập, kể cả khi nộp song song | `test_v12_*` |
| SR11 | Điểm trong miền `[0, max_score]`, ≤ 2 chữ số thập phân, từ chối NaN/Infinity/chữ số lạ | `test_v09_*` |
| SR12 | Không `pickle`; sao lưu JSON có lược đồ, nhập một giao dịch | `test_v08_*` |
| SR13 | Ô CSV không bắt đầu bằng công thức | `test_v14_*` |
| SR14 | Không lộ stack trace, thông điệp SQLite, phiên bản framework | `test_error_pages_do_not_leak_*` |
| SR15 | Ghi audit cho đăng nhập, nộp, chấm, quản trị; không ghi dữ liệu có ký tự xuống dòng | `test_audit_log_records_security_events`, `test_failed_login_logged_and_sanitized` |
| SR16 | Phụ thuộc ghim băm; `pip-audit` xanh | `test_v15_requirements_pinned_with_hashes` |

## 3. Ma trận quyền đích
Xem `labs/01_DacTa_ChucNang.md` (mục "Ma trận quyền đích"); test `test_access_matrix` là bản kiểm chứng thực thi.
