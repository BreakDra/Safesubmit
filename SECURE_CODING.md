# Chuẩn lập trình an toàn — SafeSubmit (nhóm)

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
