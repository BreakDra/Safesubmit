# Báo cáo tổng hợp — SafeSubmit (Đề tài A, CSE703153)

Phiên bản: **v1.0.0** · Nền: **v0** (baseline có lỗi V01–V16) · Ngày tạo: 2026-12-29

Báo cáo này gộp toàn bộ nội dung nộp của nhóm: báo cáo chính, thiết kế và mô hình đe dọa, yêu cầu, abuse case, sổ rủi ro, triage, chỉ số, chính sách bảo mật, chuẩn lập trình và bằng chứng kiểm thử.

## Mục lục
1. Báo cáo chính (Lab 1–9)
2. Thiết kế và mô hình đe dọa (Lab 2)
3. Yêu cầu bảo mật (Lab 1)
4. Abuse case (Lab 1)
5. Sổ rủi ro (Lab 1)
6. Khai thác trên v0 (Lab 1)
7. Chuẩn lập trình an toàn (Lab 1)
8. Triage phát hiện SAST (Lab 8)
9. Chỉ số (Tuần 10)
10. Kiểm thử chéo — trạng thái (Lab 9)
11. Chính sách bảo mật và ứng phó sự cố (Lab 9)
12. Bằng chứng kiểm thử theo lab


---

## 1. Báo cáo chính (Lab 1–9)

## Báo cáo — SafeSubmit (Đề tài A, CSE703153)

Phiên bản: **v1.0.0** (tag). Nền: **v0** (tag, baseline có lỗi V01–V16). Số liệu lấy từ `evidence/`.

### 1. Bối cảnh và rủi ro (Lab 1)
SafeSubmit là ứng dụng nộp và chấm bài lớp học (Flask, SQLite). Tài sản chính: mật khẩu, bài nộp, điểm, khóa phiên, nhật ký. Chúng tôi xác định 6 abuse case và 16 rủi ro (sổ `docs/risk_register.csv`, P×T). Baseline đo được: **31 test đạt / 204**, bandit 8 cảnh báo (3 High), ruff 11. Chi tiết: `docs/requirements.md`, `docs/abuse_cases.md`, `evidence/lab1/`.

### 2. Thiết kế và mô hình đe dọa (Lab 2)
Tách `app/` thành config, validators, db, security, uploads, dataio, services và năm blueprint. DFD mức 1 có bốn ranh giới tin cậy (TB1–TB4). STRIDE và 5 ADR trong `docs/design.md`. Thêm `SECURE_CODING.md` (16 quy tắc có ví dụ đúng/sai). Route đổi trạng thái đều là POST; thư mục tải lên nằm ngoài `static/`.

### 3. Kiểm tra đầu vào (Lab 3) — V16, V04
- `str.format` với mẫu người dùng được thay bằng `string.Template.safe_substitute`: `{user.__init__…}` được trả về nguyên văn; thông báo trả `text/plain`.
- Tải về theo id; tên tệp lưu do máy chủ sinh; `resolve_inside` chặn `..`, `/`, `\`, NUL.
- Nhật ký đăng nhập thất bại được làm sạch (không xuống dòng).
- Kết quả: `test_lab3_input.py` 2 → **22/22** (`evidence/lab3/`).

### 4. Chống tiêm nhiễm (Lab 4) — V01, V02
- Mọi truy vấn dùng `?`; tìm kiếm LIKE có `like_escape` và `ESCAPE '\'`.
- Template Jinja2 autoescape; không có `|safe` với dữ liệu người dùng.
- Header: CSP không `unsafe-inline`, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Cache-Control: no-store`. Trang lỗi chung, không traceback.
- Kết quả: `test_lab4_injection.py` 4 → **19/19**.

### 5. Xác thực, phiên, CSRF, kiểm soát truy cập (Lab 5) — V03, V05, V06, V11
- scrypt; mật khẩu 12–128 ký tự, không nằm trong danh sách phổ biến; thông báo đăng nhập chung và băm giả để cân bằng thời gian; khóa 600 s sau 5 lần sai; MD5 cũ được băm lại khi đăng nhập thành công.
- `SS_SECRET_KEY` bắt buộc ≥ 32 ký tự; cookie HttpOnly/Secure/SameSite=Lax; `session.clear()` khi đăng nhập; người dùng nạp lại từ DB mỗi request.
- CSRF token trong phiên, kiểm trước mọi POST (thiếu → 400).
- Ma trận quyền: `roles()` trả 401/403; `get_submission_for` đưa điều kiện sở hữu vào SQL, không thuộc quyền → 404.
- Quản trị: tạo/khóa tài khoản; token đặt lại một lần, lưu băm sha256, hết hạn 1 giờ; nhật ký audit.
- Kết quả: `test_lab5_access.py` 9 → **50/50**.

### 6. Tệp và đồng thời (Lab 6) — V07, V12, V13
- Danh sách trắng `.pdf .zip .txt .py`, kiểm chữ ký tệp, zip không có đường dẫn thoát ra và có giới hạn giải nén; tối đa 5 MiB (vượt → 400; cả yêu cầu > 6 MiB → 413).
- Tên lưu là uuid, ghi bằng `O_CREAT|O_EXCL`, quyền 0600.
- Đếm lượt và ghi tệp trong `BEGIN IMMEDIATE`; `UNIQUE(aid,uid,attempt_no)` và `CHECK` là lớp phòng thủ thứ hai; tệp bị từ chối không tiêu lượt.
- Khóa lạc quan khi chấm (`version`, sai → 409).
- Kết quả: `test_lab6_files.py` 5 → **22/22**, gồm test 20 luồng đồng thời (đúng 3 lần được nhận).

### 7. Miền giá trị, dữ liệu trao đổi, phụ thuộc (Lab 7) — V08, V09, V14, V15
- Điểm: regex ASCII, tối đa 4 chữ số thập phân, làm tròn 0,01, nằm trong [0, điểm tối đa]; từ chối NaN, Infinity, 1e999, chữ số toàn-rộng.
- Không `pickle`: sao lưu JSON đúng ba khóa, kiểu chặt, ≤ 1 MiB, ≤ 5000 mục; nhập trong một giao dịch, chỉ vào bài của giáo viên đang nhập.
- CSV: ô bắt đầu `= + - @ TAB CR LF` có dấu `'`; ghi bằng `csv.writer`.
- `requirements.txt` ghim phiên bản với 163 băm sha256 (`pip-compile --generate-hashes`).
- Kết quả: `test_lab7_data.py` 4 → **62/62**.

### 8. Kiểm thử an toàn (Lab 8) — V10 (kiểm trong mã)
- Bandit: 8 → **0**; ruff: 11 → **0** (cấu hình `ruff.toml`, `tests/` không lint). Triage 18 mục trong `docs/triage.csv`, mỗi mục có kết luận và lý do.
- Fuzz `fuzz/fuzz_validators.py`: 100 000 mẫu, 0 lỗi ngoài ValueError.
- DAST-lite `scripts/dast_lite.py`: khởi động máy chủ thật, 12/12 kiểm tra đạt.
- Cổng CI `.github/workflows/ci.yml`: ruff → bandit → pytest → fuzz → pip-audit → DAST-lite.

### 9. Phát hành và vận hành (Lab 9) — V10 (cấu hình)
- `debug` tắt; khóa từ môi trường; máy chủ nghe `127.0.0.1` mặc định.
- `Dockerfile`: người dùng không đặc quyền, cài bằng `--require-hashes`, dữ liệu ở `/data`.
- CLI `ssctl.py`: `init-db`, `create-user` (mật khẩu qua biến môi trường hoặc getpass), `create-assignment`, `list-users`, `export` và `backup` (0600, không ghi đè), `import-backup`, `audit`, `reset-token`.
- `SECURITY.md` có kế hoạch ứng phó sự cố 5 giai đoạn.
- Kiểm thử chéo (cần nhóm đối tác): **chưa thực hiện**, xem `docs/cross_test.md`.

### 10. Kết quả tổng hợp
| | v0 | v1.0.0 |
|---|---|---|
| Test đạt | 31 / 204 | **204 / 204** |
| Bandit | 8 | 0 |
| Ruff | 11 | 0 |
| Lỗi V01–V16 | 16 mở | 16 đã sửa (theo test) |

Chi tiết và phương pháp: `docs/metrics.md`. Bằng chứng theo lab: `evidence/lab1` … `evidence/lab9`.

### 11. Hạn chế còn lại
- Docker image chưa build được trên máy này (daemon không chạy); `Dockerfile` chưa được kiểm chứng bằng build thật.
- Throttle đăng nhập trong bộ nhớ; không chia sẻ giữa nhiều tiến trình.
- Máy chủ phát triển Flask không dành cho sản xuất.
- Không có quét mã độc cho tệp bài nộp.
- Kiểm thử chéo và buổi bảo vệ cần nhóm đối tác và giảng viên.

---

## 2. Thiết kế và mô hình đe dọa (Lab 2)

## Thiết kế và mô hình đe dọa — SafeSubmit (v1)

### 1. Kiến trúc module (Lab 2)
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

### 2. Nguyên tắc Saltzer–Schroeder (Bước 1)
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

### 3. DFD mức 1 và ranh giới tin cậy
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

### 4. STRIDE (Bước 5)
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

### 5. ADR (Architecture Decision Records)
- **ADR-1 Băm mật khẩu bằng scrypt (werkzeug).** Bối cảnh: MD5 không muối (V03). Quyết định: scrypt với tham số mặc định của werkzeug; MD5 cũ chỉ được *so sánh* khi đăng nhập và được băm lại ngay (di trú). Hệ quả: dữ liệu cũ cần một lần đăng nhập để chuyển đổi; trường hợp không đăng nhập lại thì MD5 vẫn còn — xử lý bằng báo cáo ở mục 6.
- **ADR-2 Định dạng sao lưu JSON có lược đồ (không pickle).** Quyết định: đúng ba khóa `user/assignment/score`, điểm là chuỗi hai chữ số, ≤ 1 MiB, ≤ 5000 mục, nhập một giao dịch. Hệ quả: không thể mang theo đối tượng Python; đổi lại mất khả năng thực thi mã.
- **ADR-3 Đồng thời: BEGIN IMMEDIATE + UNIQUE(aid, uid, attempt_no) + CHECK(attempt_no 1..3); khóa lạc quan cho điểm.** Quyết định: SQLite là nguồn đúng duy nhất; ghi tệp nằm trong giao dịch và được gỡ nếu COMMIT lỗi. Hệ quả: một ghi tại một thời điểm (đủ cho lớp học, không đủ cho nhiều máy chủ).
- **ADR-4 Throttle đăng nhập trong bộ nhớ tiến trình.** Quyết định: 5 lần sai / 600 s theo tên người dùng. Hệ quả: không chia sẻ giữa nhiều tiến trình; kẻ tấn công có thể khóa tạm tài khoản người khác (đánh đổi đã chấp nhận, ghi trong sổ rủi ro).
- **ADR-5 Thông báo mẫu bằng string.Template.** Quyết định: chỉ thay `$name`; không `str.format`, không `eval`. Hệ quả: người viết mẫu không có định dạng nâng cao.

### 6. Rủi ro kiến trúc còn lại (ARA)
| Rủi ro | Mức | Ghi chú / kế hoạch |
|---|---|---|
| MD5 cũ còn trong CSDL nếu sinh viên không đăng nhập lại | Trung bình | `ssctl reset-token` hoặc buộc đổi mật khẩu ở đợt sau |
| Throttle trong bộ nhớ, mất khi khởi động lại | Thấp | Chấp nhận cho một tiến trình; chuyển sang bảng DB nếu scale |
| Không có HTTPS trong môi trường phát triển (cookie Secure) | Trung bình | Triển khai sau reverse proxy TLS; xem SECURITY.md |
| Không có CAPTCHA/chống bot đăng ký | Thấp | Ngoài phạm vi; ghi nhận |
| Máy chủ phát triển Flask (`python -m app`) không dành cho sản xuất | Cao nếu đưa ra mạng | Chỉ chạy sau WSGI server + proxy TLS; mặc định bind 127.0.0.1 |
| Tệp đã nộp không quét mã độc | Trung bình | Ngoài phạm vi; tải về luôn `as_attachment` và không phục vụ từ static |

### 7. Bề mặt tấn công (Lab 2, Bước 2)
Route đổi trạng thái đều là POST: `/login`, `/logout`, `/register`, `/reset`, `/submit/<aid>`, `/grade/<id>`, `/import`, `/assignments`, `/assignments/<id>/notice`, `/admin/users`, `/admin/users/<id>/active`, `/admin/users/<id>/reset`. Thư mục tải lên `uploads/` nằm ngoài `app/static/`.

---

## 3. Yêu cầu bảo mật (Lab 1)

## Yêu cầu bảo mật (SR) — SafeSubmit

### 1. Tài sản, CIA, tác nhân, bề mặt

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

### 2. Yêu cầu bảo mật (kiểm chứng được)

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

### 3. Ma trận quyền đích
Xem `labs/01_DacTa_ChucNang.md` (mục "Ma trận quyền đích"); test `test_access_matrix` là bản kiểm chứng thực thi.

---

## 4. Abuse case (Lab 1)

## Abuse case — SafeSubmit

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

---

## 5. Sổ rủi ro (Lab 1)

| id | mo_ta | tai_san | P | T | diem | muc | bien_phap | lab | trang_thai | ma_loi |
|---|---|---|---|---|---|---|---|---|---|---|
| R01 | SQL injection đăng nhập và tìm kiếm | users/submissions | 3 | 3 | 9 | Cao | Tham số hóa; LIKE escape | 4 | Mở (v0) | V01 |
| R02 | XSS ghi chú/nhận xét/tìm kiếm/tên tệp | phiên giáo viên | 3 | 3 | 9 | Cao | Autoescape; CSP | 4 | Mở (v0) | V02 |
| R03 | Mật khẩu MD5 không muối | users | 3 | 3 | 9 | Cao | scrypt; migrate khi đăng nhập | 5 | Mở (v0) | V03 |
| R04 | Path traversal tải về/tên tệp | hệ tệp máy chủ | 2 | 3 | 6 | Cao | resolve_inside; tên do máy chủ sinh | 3 | Mở (v0) | V04 |
| R05 | IDOR xem/tải bài người khác | bài nộp | 3 | 3 | 9 | Cao | get_submission_or_404 | 5 | Mở (v0) | V05 |
| R06 | Thiếu CSRF khi chấm | điểm | 2 | 3 | 6 | Trung bình | Token CSRF | 5 | Mở (v0) | V06 |
| R07 | TOCTOU khi lưu tệp | hệ tệp | 2 | 2 | 4 | Trung bình | O_CREAT/O_EXCL | 6 | Mở (v0) | V07 |
| R08 | Deserialize pickle sao lưu | máy chủ | 2 | 3 | 6 | Cao | JSON có lược đồ | 7 | Mở (v0) | V08 |
| R09 | Điểm không kiểm miền | điểm | 3 | 2 | 6 | Trung bình | parse_score; kiểm max_score | 7 | Mở (v0) | V09 |
| R10 | debug=True | cấu hình/máy chủ | 2 | 3 | 6 | Cao | Bỏ debug; bind 127.0.0.1 | 8/9 | Mở (v0) | V10 |
| R11 | Khóa "dev" và cookie trần | phiên | 3 | 3 | 9 | Cao | Khóa từ env; cờ cookie | 5 | Mở (v0) | V11 |
| R12 | Đua giới hạn 3 lần nộp | bài nộp | 2 | 2 | 4 | Trung bình | BEGIN IMMEDIATE; UNIQUE | 6 | Mở (v0) | V12 |
| R13 | Tải lên không giới hạn loại/cỡ | máy chủ | 3 | 2 | 6 | Trung bình | Danh sách trắng; magic; 5 MiB | 6 | Mở (v0) | V13 |
| R14 | CSV injection | máy giáo viên | 2 | 2 | 4 | Trung bình | csv_cell | 7 | Mở (v0) | V14 |
| R15 | Phụ thuộc không ghim/không quét CVE | chuỗi cung ứng | 2 | 2 | 4 | Trung bình | requirements hash; pip-audit | 7 | Mở (v0) | V15 |
| R16 | str.format với mẫu người dùng | khóa phiên | 2 | 3 | 6 | Cao | string.Template | 3 | Mở (v0) | V16 |

---

## 6. Khai thác trên v0 (Lab 1)

## Khai thác trên v0 (payload ↔ lỗi)

> Kết quả cột "trên v0" suy ra từ mã nguồn và từ test đỏ tương ứng (xem cột test ở `docs/requirements.md`); chưa chạy thủ công từng payload trên máy chủ.

Chạy trên máy nhóm, không triển khai ra mạng. Mỗi dòng: payload, kết quả quan sát trên v0, lỗi gốc.

| # | Payload / thao tác | Kết quả trên v0 | Lỗi |
|---|---|---|---|
| E1 | `POST /login` name=`' OR '1'='1' --` | Đăng nhập được (không cần mật khẩu) | V01 |
| E2 | `POST /submission` comment=`<script>alert(1)</script>` rồi giáo viên mở bài | Script được chèn vào HTML | V02 |
| E3 | `GET /submission/<id>` với id bài người khác | Trả nội dung (không kiểm sở hữu) | V05 |
| E4 | `POST /grade/<id>` không có token CSRF từ trang ngoài | Chấp nhận | V06 |
| E5 | `GET /notify?tpl={user.__init__.__globals__[app].secret_key}` | Lộ `secret_key` = `dev` | V16 |
| E6 | `GET /download?name=../secret.txt` | Đọc tệp ngoài thư mục upload | V04 |
| E7 | `POST /import` với pickle có `__reduce__` | Mã được thực thi (kiểm bằng biến môi trường vô hại) | V08 |
| E8 | `POST /grade/<id>` score=`1e999` | Lưu `inf` | V09 |
| E9 | Tên sinh viên `=1+1` rồi `GET /export` | Ô CSV là công thức | V14 |
| E10 | Lỗi 500 khi mở trang | Bật `debug=True` nên lộ traceback | V10 |

---

## 7. Chuẩn lập trình an toàn (Lab 1)

## Chuẩn lập trình an toàn — SafeSubmit (nhóm)

Tham chiếu: OWASP ASVS 4.0, CWE Top 25, CERT/PEP 8 (phần bảo mật), Flask Security Considerations.
Mỗi quy tắc có ví dụ **sai** (lỗi ở v0) và **đúng**, cùng công cụ kiểm tra.

| # | Quy tắc | Sai (v0) | Đúng | Kiểm tra |
|---|---|---|---|---|
| R1 | Mọi truy vấn SQL dùng tham số `?`, không nối chuỗi | `"... WHERE name='%s'" % name` (V01) | `execute("... WHERE name=?", (name,))` | test_lab4_injection, bandit B608 |
| R2 | Mẫu LIKE escape `%`, `_`, `\` và có `ESCAPE` | `LIKE '%' + q + '%'` (V01) | `LIKE ? ESCAPE '\\'` với `like_escape(q)` | test_v01_search_payloads_are_literal |
| R3 | Dữ liệu ngoài được chuẩn hóa NFC rồi kiểm bằng danh sách trắng (`fullmatch`) | Không kiểm (V04, V09) | `validators.username/title/text_block/parse_score` | fuzz + hypothesis |
| R4 | Không dùng `str.format`/f-string với mẫu do người dùng cung cấp | `tpl.format(user=U(...))` (V16) | `string.Template.safe_substitute` | test_v16_* |
| R5 | Không tin tên tệp từ client; tên lưu do máy chủ sinh, ghi bằng `O_CREAT\|O_EXCL` | `os.path.join(UPLOADS, f.filename)` (V04, V07, V13) | `uuid4().hex + ext`, `os.open(..., O_EXCL, 0o600)` | test_v13_stored_name_* |
| R6 | Đường dẫn luôn `resolve()` và kiểm `is_relative_to(base)` | `send_file(os.path.join(UPLOADS, name))` (V04) | `resolve_inside(base, name)` | test_v04_* |
| R7 | Mật khẩu băm bằng scrypt (werkzeug), không MD5/SHA trần; so sánh bằng `hmac.compare_digest` | `md5(pw)` (V03) | `generate_password_hash(pw, method="scrypt")` | test_v03_password_not_md5 |
| R8 | Kiểm quyền ở máy chủ trên *mọi* request, theo mặc định từ chối; không thuộc quyền → 404 | Không kiểm sở hữu bài nộp (V05) | `get_submission_or_404` với điều kiện sở hữu trong truy vấn | test_access_matrix |
| R9 | Mọi POST thay đổi trạng thái có token CSRF; chỉ dùng POST | `/grade` không token (V06) | `csrf_check` trước mọi POST, `/grade` và `/import` chỉ POST | test_v06_post_without_csrf_rejected |
| R10 | Cookie phiên `HttpOnly`, `Secure`, `SameSite=Lax`; khóa bí mật từ môi trường, ≥ 32 ký tự | `secret_key="dev"`, cookie trần (V11) | `config.load()` bắt buộc `SS_SECRET_KEY` | test_v11_* |
| R11 | Chống cố định phiên: `session.clear()` khi đăng nhập; nạp lại người dùng từ DB mỗi request | Phiên giữ nguyên (V11) | `login()` gọi `session.clear()`; `load_user()` kiểm `active` | test_v11_session_cleared_on_login |
| R12 | Mã hóa đầu ra theo ngữ cảnh: template autoescape, cấm `|safe` với dữ liệu người dùng | Ghép chuỗi HTML (V02) | Jinja2 template | test_v02_* |
| R13 | Không lộ lỗi nội bộ: trang lỗi chung, không stack trace, không thông điệp SQLite | Flask debug (V10) | `errorhandler` cho 400–500 | test_error_pages_do_not_leak_* |
| R14 | Không deserialize dữ liệu không tin cậy bằng `pickle`; dữ liệu trao đổi là JSON có lược đồ | `pickle.loads(upload)` (V08) | `dataio.load_backup` kiểm kiểu/khóa/kích thước, một giao dịch | test_v08_* |
| R15 | Ô CSV bắt đầu `= + - @ TAB CR LF` được thêm `'`; ghi qua `csv.writer` | `"%s,%s" % (name, score)` (V14) | `dataio.csv_cell` | test_v14_* |
| R16 | Phụ thuộc ghim phiên bản + băm (`--require-hashes`), quét CVE bằng `pip-audit` | `flask` không ghim (V15) | `requirements.txt` do `pip-compile --generate-hashes` | test_v15_* |

---

## 8. Triage phát hiện SAST (Lab 8)

| id | cong_cu | ma_quy_tac | vi_tri_v0 | phat_hien | ket_luan | ly_do_va_bien_phap | lab | ma_loi |
|---|---|---|---|---|---|---|---|---|
| T01 | bandit | B403 | safesubmit_v0.py:3 | Import pickle | Thật sự và đã sửa | Bỏ pickle; sao lưu dùng JSON có lược đồ (app/dataio.py) | 7 | V08 |
| T02 | bandit | B105 | safesubmit_v0.py:7 | Khóa bí mật "dev" viết cứng | Thật sự và đã sửa | Khóa lấy từ SS_SECRET_KEY; ≥ 32 ký tự; không có mặc định (app/config.py) | 5 | V11 |
| T03 | bandit | B324 | safesubmit_v0.py:47 | MD5 băm mật khẩu mới | Thật sự và đã sửa | Lưu scrypt; MD5 chỉ so sánh để di trú và băm lại ngay (app/security.py) | 5 | V03 |
| T04 | bandit | B608 | safesubmit_v0.py:55 | Nối chuỗi SQL đăng nhập | Thật sự và đã sửa | Truy vấn tham số `?` (app/services.py:authenticate) | 4 | V01 |
| T05 | bandit | B324 | safesubmit_v0.py:56 | MD5 trong điều kiện đăng nhập | Thật sự và đã sửa | Như T03 | 5 | V03 |
| T06 | bandit | B608 | safesubmit_v0.py:113 | Nối chuỗi SQL tìm kiếm | Thật sự và đã sửa | LIKE tham số hóa + like_escape + ESCAPE (app/services.py:search) | 4 | V01 |
| T07 | bandit | B301 | safesubmit_v0.py:134 | pickle.loads trên dữ liệu người dùng | Thật sự và đã sửa | Như T01 | 7 | V08 |
| T08 | bandit | B201 | safesubmit_v0.py:146 | app.run(debug=True) | Thật sự và đã sửa | Không debug; app/__main__.py bind 127.0.0.1 | 8 | V10 |
| T09 | ruff | S105 | safesubmit_v0.py:7 | Như T02 | Thật sự và đã sửa | Như T02 | 5 | V11 |
| T10 | ruff | S324 | safesubmit_v0.py:47/56 | Như T03/T05 | Thật sự và đã sửa | Như T03 | 5 | V03 |
| T11 | ruff | S608 | safesubmit_v0.py:55/113 | Như T04/T06 | Thật sự và đã sửa | Như T04/T06 | 4 | V01 |
| T12 | ruff | S301 | safesubmit_v0.py:134 | Như T07 | Thật sự và đã sửa | Như T07 | 7 | V08 |
| T13 | ruff | S201 | safesubmit_v0.py:146 | Như T08 | Thật sự và đã sửa | Như T08 | 8 | V10 |
| T14 | ruff | E401/F401 | safesubmit_v0.py:3 | Import thừa (csv/io) và nhiều import trên một dòng | Thật sự và đã sửa | Module viết lại; ruff sạch trên app/ và ssctl.py | 2 | — |
| T15 | ruff | E501 | toàn bộ | Dòng dài quá 88 ký tự | Chấp nhận | Đặt line-length=120 trong ruff.toml (quy ước của nhóm); không cần đổi mã | 8 | — |
| T16 | bandit | B324 (usedforsecurity) | app/security.py:verify_password | MD5 còn trong mã để so sánh di trú | Chấp nhận | Có chủ đích: chỉ so sánh khi đăng nhập |  đặt usedforsecurity=False; không lưu MD5 mới; ghi trong ADR-1 | 5 | V03 |
| T17 | ruff | B017 (tests) | tests/test_lab5_access.py:110 | assertRaises(Exception) trong bộ test chung | Dương tính giả | Bộ test chung không sửa (quy định của đề tài); ruff loại trừ tests/ | 8 | — |
| T18 | bandit/ruff | B310/S310 | scripts/dast_lite.py:49 | urlopen trên URL | Dương tính giả | URL luôn là http://127.0.0.1:<cổng> do chính script chọn; không nhận URL từ đầu vào ngoài; có chú thích noqa/nosec kèm lý do | 8 | — |

---

## 9. Chỉ số (Tuần 10)

## Chỉ số (Tuần 10) — SafeSubmit v0 → v1.0.0

Số liệu đo trên máy nhóm, từ `evidence/`. Không có số liệu thời gian sửa vì nhóm không ghi nhận giờ làm trong từng lab.

| Chỉ số | v0 (baseline) | v1.0.0 | Nguồn |
|---|---|---|---|
| Lỗi V01–V16 còn mở | 16 | 0 (kiểm bằng test ở mục "Lỗi đã sửa") | `docs/triage.csv`, `docs/risk_register.csv` |
| Test đạt / tổng | 31 / 204 (15,2%) | 204 / 204 (100%) | `evidence/lab*/pytest_before.txt`, `pytest_after.txt`, `evidence/full_suite_after.txt` |
| Phát hiện SAST (bandit, `-ll -ii` không lọc) | 8 (3 High, 3 Medium, 2 Low) | 0 | `evidence/lab1/bandit_before.txt`, `evidence/lab8/bandit_after.txt` |
| Cảnh báo ruff (E,F,W,B,S) | 11 | 0 | `evidence/lab1/ruff_before.txt`, `evidence/lab8/ruff_after.txt` |
| Fuzz validators | — | 100 000 mẫu, 0 lỗi ngoài ValueError | `evidence/lab8/fuzz.txt` |
| DAST-lite | — | 12 / 12 đạt | `evidence/lab8/dast_lite.txt` |
| Phụ thuộc có băm | không | 163 băm sha256 | `requirements.txt` |
| Số dòng mã ứng dụng (không tính test) | 146 (một tệp) | xem `wc -l app/*.py ssctl.py` | — |

### Lỗi đã sửa theo lab (test chuyển đỏ → xanh)
| Lab | Lỗi | Test trước → sau |
|---|---|---|
| 2 | Cấu trúc module, tài liệu thiết kế | 1 đỏ → 0 đỏ (`test_lab2_*`) |
| 3 | V16, V04 | 20 đỏ → 0 đỏ (`test_lab3_input.py`: 2 → 22 xanh) |
| 4 | V01, V02 | 15 đỏ → 0 đỏ (`test_lab4_injection.py`: 4 → 19 xanh) |
| 5 | V03, V05, V06, V11 | 41 đỏ → 0 đỏ (9 → 50 xanh) |
| 6 | V07, V12, V13 | 17 đỏ → 0 đỏ (5 → 22 xanh) |
| 7 | V08, V09, V14, V15 | 58 đỏ → 0 đỏ (4 → 62 xanh) |
| 8 | V10 kiểm trong mã, hợp đồng CI | 17 đỏ → 0 đỏ (1 → 18 xanh) |
| 9 | ssctl, Dockerfile, quản trị | 3 đỏ → 0 đỏ (`test_lab9_ops.py`) |

### Hồi cứu (Tuần 10)
- **Sửa sai lần đầu:** (1) `exception` của dịch vụ bị định nghĩa lặp ở hai nơi nên trình xử lý lỗi không khớp (ra 500 thay vì 404/409/429); sửa bằng một nguồn `app/errors.py`. (2) Audit nhận nguyên dict người dùng thay vì mã số; sửa trong `audit()`. (3) Console Windows cp1252 làm `ssctl` và fuzz lỗi khi in tiếng Việt; sửa bằng `reconfigure(encoding="utf-8")`.
- **Đánh đổi:** throttle trong bộ nhớ; scrypt làm chậm đăng nhập hàng loạt (xem ADR-1).

### Bảo vệ (Tuần 10)
Mỗi thành viên giải thích một lỗi từ payload đến dòng sửa: dùng `docs/exploits_v0.md` (E1–E10) và `docs/requirements.md`. Buổi bảo vệ thực hiện trực tiếp với nhóm — không do tài liệu này thay thế.

---

## 10. Kiểm thử chéo — trạng thái (Lab 9)

## Kiểm thử chéo (Lab 9, Bước 5) — trạng thái

**Yêu cầu:** hai nhóm đổi bản `v6`, mỗi nhóm viết ≥ 5 khai thác (payload ↔ lỗi) và nộp báo cáo.

**Trạng thái:** chưa thực hiện — cần nhóm đối tác. Phần của nhóm đã có:
- `docs/exploits_v0.md`: 10 khai thác mẫu trên v0 (E1–E10), mỗi cái có payload và lỗi gốc Vxx.

**Mẫu biên bản kiểm thử chéo (điền khi có nhóm đối tác):**

| # | Payload | Endpoint | Kết quả quan sát | Lỗi (Vxx) | Đã vá ở v1.0.0? (test) |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | | | | | |

---

## 11. Chính sách bảo mật và ứng phó sự cố (Lab 9)

## SECURITY.md — Chính sách bảo mật và kế hoạch ứng phó (SafeSubmit v1.0.0)

### 1. Phạm vi và cảnh báo triển khai
- SafeSubmit là bài tập lớp học. **Không triển khai ra Internet mà không có reverse proxy TLS, quản trị khóa và sao lưu.**
- Máy chủ phát triển Flask (`python -m app`) không dành cho sản xuất; khi triển khai thật cần WSGI server (ví dụ gunicorn) sau proxy TLS. Hạn chế này ghi trong `docs/design.md` (mục 6, dòng "Máy chủ phát triển").
- Image Docker chạy người dùng `ss` (UID 10001), không đặc quyền; dữ liệu ở `/data` (quyền 0700); chỉ publish cổng cho `127.0.0.1`.

### 2. Cấu hình an toàn bắt buộc
| Thiết lập | Giá trị | Cách đặt |
|---|---|---|
| `SS_SECRET_KEY` | ≥ 32 ký tự ngẫu nhiên, không commit | biến môi trường; thiếu → ứng dụng không khởi động |
| `SS_HOST` | `127.0.0.1` (mặc định) | chỉ đổi `0.0.0.0` trong container, kèm `-p 127.0.0.1:…` |
| Cookie phiên | HttpOnly, Secure, SameSite=Lax | mặc định, không tắt được qua cấu hình |
| Debug | Tắt | mã nguồn không có `debug=True` (kiểm bằng test) |

### 3. Báo cáo lỗ hổng
Báo cho nhóm qua kênh của lớp (trưởng nhóm). Ghi: payload, bước tái hiện, phiên bản (tag), tác động. Không công khai khai thác trước khi nhóm vá và kiểm bằng test hồi quy. Không thử nghiệm trên máy chủ không thuộc nhóm.

### 4. Kế hoạch ứng phó sự cố (ngắn)
| Giai đoạn | Việc cần làm | Công cụ |
|---|---|---|
| Phát hiện | Xem nhật ký: `login_failed` tăng bất thường, `login throttled`, `grade` ngoài giờ, `import` lạ | `ssctl audit --limit 200`; trang `/admin/audit` |
| Khoanh vùng | Khóa tài khoản nghi ngờ | trang `/admin/users/<id>` → Khóa; hoặc cơ sở dữ liệu |
| Ngăn chặn | Đổi `SS_SECRET_KEY` (vô hiệu hóa mọi phiên hiện có); cấp lại token đặt lại cho tài khoản bị ảnh hưởng | khởi động lại với khóa mới; `ssctl reset-token --user <tên>` |
| Khôi phục | Khôi phục CSDL và thư mục `uploads` từ bản sao lưu gần nhất; kiểm `ssctl list-users` | `ssctl import-backup` cho điểm; sao lưu tệp hệ thống |
| Rút kinh nghiệm | Ghi vào `docs/risk_register.csv`; thêm test hồi quy trước khi vá | `pytest`, `scripts/dast_lite.py` |

Thời gian mục tiêu: khoanh vùng trong 1 giờ kể từ khi phát hiện; khôi phục điểm trong 1 ngày học.

### 5. Điểm cần nhớ
- Sao lưu JSON chỉ chứa điểm; không chứa mật khẩu hay tệp bài nộp. Tệp `/export` và sao lưu được tạo quyền 0600 bởi `ssctl`.
- Token đặt lại chỉ hiển thị một lần; CSDL chỉ lưu băm sha256.

---

## 12. Bằng chứng kiểm thử theo lab

Số liệu lấy từ `evidence/lab*/pytest_before.txt` (chạy trên tag v0) và `pytest_after.txt` (chạy trên v1.0.0). Chi tiết đầy đủ nằm trong thư mục `evidence/`.

| Lab | Trước (v0) | Sau (v1.0.0) |
|---|---|---|
| Lab 1 | 5 passed, 3 deselected in 0.58s | 5 passed, 3 deselected in 1.86s |
| Lab 2 | 1 failed, 2 passed, 5 deselected in 0.51s | 3 passed, 5 deselected in 0.50s |
| Lab 3 | 20 failed, 2 passed in 1.34s | 22 passed in 4.47s |
| Lab 4 | 15 failed, 4 passed in 1.68s | 19 passed in 7.34s |
| Lab 5 | 41 failed, 9 passed in 2.68s | 50 passed in 14.19s |
| Lab 6 | 17 failed, 5 passed in 2.83s | 22 passed in 10.41s |
| Lab 7 | 58 failed, 4 passed in 4.23s | 62 passed in 15.52s |
| Lab 8 | 17 failed, 1 passed in 0.84s | 18 passed in 1.29s |
| Lab 9 | 3 failed in 0.41s | 3 passed in 5.10s |

Kết quả bổ sung: toàn bộ bộ test 204/204 đạt; `pip-audit`: không có lỗ hổng đã biết; bandit và ruff: 0 cảnh báo; fuzz 100.000 mẫu: 0 lỗi ngoài ValueError; DAST-lite: 12/12 đạt.
