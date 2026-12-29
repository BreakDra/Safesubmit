# Thiết kế và mô hình đe dọa — SafeSubmit (v1)

## 1. Kiến trúc module (Lab 2)
```
app/
  config.py      cấu hình từ env; bắt buộc SS_SECRET_KEY ≥ 32 ký tự; hằng số giới hạn
  validators.py  danh sách trắng, NFC, ValidationError(ValueError), parse_score, resolve_inside, render_notice
  db.py          kết nối SQLite, lược đồ, tx() = BEGIN IMMEDIATE, audit()
  security.py    scrypt, CSRF, load_user, roles() (401/403), LoginThrottle
  uploads.py     check_upload (đuôi, chữ ký, zip an toàn), save_new_file (O_EXCL, 0600)
  dataio.py      csv_cell, export_csv, dump_backup, parse_backup (JSON có lược đồ)
  services.py    nghiệp vụ; mọi truy vấn sở hữu nằm trong SQL
  errors.py      NotFound/LimitReached/Conflict → 404/429/409
  blueprints/    auth · assignments · submissions · grading · admin
  templates/, static/  giao diện (autoescape; CSP không unsafe-inline)
ssctl.py         CLI vận hành (Lab 9)
```
Ranh giới `blueprints → services → db/uploads/dataio` một chiều; route không chạm SQL trực tiếp (trừ `get_db` truyền vào).

## 2. Nguyên tắc Saltzer–Schroeder (Bước 1)
| Nguyên tắc | Vi phạm trong v0 | Khắc phục |
|---|---|---|
| Mặc định từ chối (fail-safe defaults) | `/submission/<id>` không kiểm quyền (V05) | `roles()` + điều kiện sở hữu trong SQL; không thuộc quyền → 404 |
| Đặc quyền tối thiểu | Mọi tài khoản dùng chung `secret_key="dev"`; admin đọc được mọi thứ | Khóa từ env; admin chỉ quản trị tài khoản/audit |
| Kiểm tra đầy đủ (complete mediation) | Phân quyền chỉ ở `/grade`, `/export`; `/download` không kiểm (V04, V05) | `csrf_protect` và `roles()` chạy trước mọi view; `load_user` nạp lại từ DB mỗi request |
| Thiết kế mở (open design) | Không phụ thuộc bí mật mã hóa | Bí mật chỉ là khóa và token; thuật toán công khai (scrypt, sha256) |
| Tách đặc quyền (separation of privilege) | Một vai trò "dev" đủ mọi việc | Ba vai trò tách bạch; quản trị không xem bài nộp (403) |
| Tối thiểu cơ chế chung (least common mechanism) | Trạng thái phiên và đếm lần nộp dùng chung không khóa | Giao dịch `BEGIN IMMEDIATE` cho đếm + ghi; throttle theo khóa |
| Dễ dùng đúng (psychological acceptability) | Lỗi trả 500 với traceback | Trang lỗi chung, thông báo tiếng Việt rõ ràng |
| Ghi nhận (audit) | Không có nhật ký | Bảng `audit`, ghi đăng nhập, nộp, chấm, quản trị |

## 3. DFD mức 1 và ranh giới tin cậy
```
 [Trình duyệt / ssctl] --TB1--> [Flask: blueprints+services] --TB2--> [SQLite]
                                        |
                                       TB3
                                        v
                          [uploads/ (ngoài static/), tệp xuất/sao lưu]
 [Quản trị viên cục bộ] --TB4--> [ssctl] --> [services] (cùng lớp nghiệp vụ, không qua HTTP)
```
| Ranh giới | Dữ liệu không tin cậy đi qua | Kiểm soát |
|---|---|---|
| TB1 trình duyệt ↔ máy chủ | form, query `q`/`tpl`/`page`, tên tệp, nội dung tệp, JSON sao lưu, cookie | validators, check_upload, parse_backup, CSRF, cookie HttpOnly/Secure/SameSite |
| TB2 ứng dụng ↔ SQLite | tên người dùng, từ khóa LIKE, điểm | truy vấn tham số `?`; `like_escape` + `ESCAPE`; kiểu INTEGER/REAL; CHECK/UNIQUE |
| TB3 ứng dụng ↔ hệ tệp | tên lưu, đường dẫn tải về | tên do máy chủ sinh (uuid); `resolve_inside`; `O_CREAT\|O_EXCL\|O_NOFOLLOW`, quyền 0600 |
| TB4 CLI ↔ dịch vụ | đối số dòng lệnh, file sao lưu | mật khẩu qua env/getpass; xuất 0600 không ghi đè; cùng `services` |

## 4. STRIDE (Bước 5)
| Thành phần | Mối đe dọa | Biện pháp | Lỗi gốc Vxx |
|---|---|---|---|
| Đăng nhập (`/login`) | S: mạo danh; T: SQLi; I: lộ lỗi | Truy vấn tham số, băm scrypt, thông báo chung, throttle | V01, V03, V11 |
| Phiên | S: cố định phiên; I: cookie trần | `session.clear()`, cờ cookie, khóa từ env | V11 |
| Nộp bài (`/submit`) | T: ghi đè tệp; D: vượt giới hạn; E: tệp độc | O_EXCL, BEGIN IMMEDIATE + UNIQUE, danh sách trắng + chữ ký + zip an toàn | V07, V12, V13 |
| Xem/tải bài (`/submission`, `/download`) | I: IDOR; I: path traversal | Điều kiện sở hữu trong SQL; tên lưu do máy chủ sinh | V04, V05 |
| Chấm (`/grade`) | T: CSRF; T: lost update; T: điểm sai miền | Token CSRF; khóa lạc quan; parse_score | V06, V09, V12 |
| Tìm kiếm (`/search`) | I: SQLi; I: XSS phản chiếu | Tham số hóa + LIKE escape; autoescape | V01, V02 |
| Xuất CSV (`/export`) | T: CSV injection | `csv_cell` | V14 |
| Sao lưu/nhập (`/backup`, `/import`) | E: RCE qua pickle; T: nhập dở dang | JSON có lược đồ; một giao dịch | V08 |
| Thông báo (`/notify`) | I: đọc khóa qua format; E: truy cập thuộc tính | string.Template; text/plain | V16 |
| Lỗi/cấu hình | I: lộ traceback; E: debug console | errorhandler chung; không debug; bind 127.0.0.1 | V10 |
| Phụ thuộc | T: gói bị đổi/lỗ hổng đã biết | requirements có băm; pip-audit | V15 |

## 5. ADR (Architecture Decision Records)
- **ADR-1 Băm mật khẩu bằng scrypt (werkzeug).** Bối cảnh: MD5 không muối (V03). Quyết định: scrypt với tham số mặc định của werkzeug; MD5 cũ chỉ được *so sánh* khi đăng nhập và được băm lại ngay (di trú). Hệ quả: dữ liệu cũ cần một lần đăng nhập để chuyển đổi; trường hợp không đăng nhập lại thì MD5 vẫn còn — xử lý bằng báo cáo ở mục 6.
- **ADR-2 Định dạng sao lưu JSON có lược đồ (không pickle).** Quyết định: đúng ba khóa `user/assignment/score`, điểm là chuỗi hai chữ số, ≤ 1 MiB, ≤ 5000 mục, nhập một giao dịch. Hệ quả: không thể mang theo đối tượng Python; đổi lại mất khả năng thực thi mã.
- **ADR-3 Đồng thời: BEGIN IMMEDIATE + UNIQUE(aid, uid, attempt_no) + CHECK(attempt_no 1..3); khóa lạc quan cho điểm.** Quyết định: SQLite là nguồn đúng duy nhất; ghi tệp nằm trong giao dịch và được gỡ nếu COMMIT lỗi. Hệ quả: một ghi tại một thời điểm (đủ cho lớp học, không đủ cho nhiều máy chủ).
- **ADR-4 Throttle đăng nhập trong bộ nhớ tiến trình.** Quyết định: 5 lần sai / 600 s theo tên người dùng. Hệ quả: không chia sẻ giữa nhiều tiến trình; kẻ tấn công có thể khóa tạm tài khoản người khác (đánh đổi đã chấp nhận, ghi trong sổ rủi ro).
- **ADR-5 Thông báo mẫu bằng string.Template.** Quyết định: chỉ thay `$name`; không `str.format`, không `eval`. Hệ quả: người viết mẫu không có định dạng nâng cao.

## 6. Rủi ro kiến trúc còn lại (ARA)
| Rủi ro | Mức | Ghi chú / kế hoạch |
|---|---|---|
| MD5 cũ còn trong CSDL nếu sinh viên không đăng nhập lại | Trung bình | `ssctl reset-token` hoặc buộc đổi mật khẩu ở đợt sau |
| Throttle trong bộ nhớ, mất khi khởi động lại | Thấp | Chấp nhận cho một tiến trình; chuyển sang bảng DB nếu scale |
| Không có HTTPS trong môi trường phát triển (cookie Secure) | Trung bình | Triển khai sau reverse proxy TLS; xem SECURITY.md |
| Không có CAPTCHA/chống bot đăng ký | Thấp | Ngoài phạm vi; ghi nhận |
| Máy chủ phát triển Flask (`python -m app`) không dành cho sản xuất | Cao nếu đưa ra mạng | Chỉ chạy sau WSGI server + proxy TLS; mặc định bind 127.0.0.1 |
| Tệp đã nộp không quét mã độc | Trung bình | Ngoài phạm vi; tải về luôn `as_attachment` và không phục vụ từ static |

## 7. Bề mặt tấn công (Lab 2, Bước 2)
Route đổi trạng thái đều là POST: `/login`, `/logout`, `/register`, `/reset`, `/submit/<aid>`, `/grade/<id>`, `/import`, `/assignments`, `/assignments/<id>/notice`, `/admin/users`, `/admin/users/<id>/active`, `/admin/users/<id>/reset`. Thư mục tải lên `uploads/` nằm ngoài `app/static/`.
