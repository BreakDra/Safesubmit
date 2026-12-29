# Báo cáo — SafeSubmit (Đề tài A, CSE703153)

Phiên bản: **v1.0.0** (tag). Nền: **v0** (tag, baseline có lỗi V01–V16). Số liệu lấy từ `evidence/`.

## 1. Bối cảnh và rủi ro (Lab 1)
SafeSubmit là ứng dụng nộp và chấm bài lớp học (Flask, SQLite). Tài sản chính: mật khẩu, bài nộp, điểm, khóa phiên, nhật ký. Chúng tôi xác định 6 abuse case và 16 rủi ro (sổ `docs/risk_register.csv`, P×T). Baseline đo được: **31 test đạt / 204**, bandit 8 cảnh báo (3 High), ruff 11. Chi tiết: `docs/requirements.md`, `docs/abuse_cases.md`, `evidence/lab1/`.

## 2. Thiết kế và mô hình đe dọa (Lab 2)
Tách `app/` thành config, validators, db, security, uploads, dataio, services và năm blueprint. DFD mức 1 có bốn ranh giới tin cậy (TB1–TB4). STRIDE và 5 ADR trong `docs/design.md`. Thêm `SECURE_CODING.md` (16 quy tắc có ví dụ đúng/sai). Route đổi trạng thái đều là POST; thư mục tải lên nằm ngoài `static/`.

## 3. Kiểm tra đầu vào (Lab 3) — V16, V04
- `str.format` với mẫu người dùng được thay bằng `string.Template.safe_substitute`: `{user.__init__…}` được trả về nguyên văn; thông báo trả `text/plain`.
- Tải về theo id; tên tệp lưu do máy chủ sinh; `resolve_inside` chặn `..`, `/`, `\`, NUL.
- Nhật ký đăng nhập thất bại được làm sạch (không xuống dòng).
- Kết quả: `test_lab3_input.py` 2 → **22/22** (`evidence/lab3/`).

## 4. Chống tiêm nhiễm (Lab 4) — V01, V02
- Mọi truy vấn dùng `?`; tìm kiếm LIKE có `like_escape` và `ESCAPE '\'`.
- Template Jinja2 autoescape; không có `|safe` với dữ liệu người dùng.
- Header: CSP không `unsafe-inline`, `nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Cache-Control: no-store`. Trang lỗi chung, không traceback.
- Kết quả: `test_lab4_injection.py` 4 → **19/19**.

## 5. Xác thực, phiên, CSRF, kiểm soát truy cập (Lab 5) — V03, V05, V06, V11
- scrypt; mật khẩu 12–128 ký tự, không nằm trong danh sách phổ biến; thông báo đăng nhập chung và băm giả để cân bằng thời gian; khóa 600 s sau 5 lần sai; MD5 cũ được băm lại khi đăng nhập thành công.
- `SS_SECRET_KEY` bắt buộc ≥ 32 ký tự; cookie HttpOnly/Secure/SameSite=Lax; `session.clear()` khi đăng nhập; người dùng nạp lại từ DB mỗi request.
- CSRF token trong phiên, kiểm trước mọi POST (thiếu → 400).
- Ma trận quyền: `roles()` trả 401/403; `get_submission_for` đưa điều kiện sở hữu vào SQL, không thuộc quyền → 404.
- Quản trị: tạo/khóa tài khoản; token đặt lại một lần, lưu băm sha256, hết hạn 1 giờ; nhật ký audit.
- Kết quả: `test_lab5_access.py` 9 → **50/50**.

## 6. Tệp và đồng thời (Lab 6) — V07, V12, V13
- Danh sách trắng `.pdf .zip .txt .py`, kiểm chữ ký tệp, zip không có đường dẫn thoát ra và có giới hạn giải nén; tối đa 5 MiB (vượt → 400; cả yêu cầu > 6 MiB → 413).
- Tên lưu là uuid, ghi bằng `O_CREAT|O_EXCL`, quyền 0600.
- Đếm lượt và ghi tệp trong `BEGIN IMMEDIATE`; `UNIQUE(aid,uid,attempt_no)` và `CHECK` là lớp phòng thủ thứ hai; tệp bị từ chối không tiêu lượt.
- Khóa lạc quan khi chấm (`version`, sai → 409).
- Kết quả: `test_lab6_files.py` 5 → **22/22**, gồm test 20 luồng đồng thời (đúng 3 lần được nhận).

## 7. Miền giá trị, dữ liệu trao đổi, phụ thuộc (Lab 7) — V08, V09, V14, V15
- Điểm: regex ASCII, tối đa 4 chữ số thập phân, làm tròn 0,01, nằm trong [0, điểm tối đa]; từ chối NaN, Infinity, 1e999, chữ số toàn-rộng.
- Không `pickle`: sao lưu JSON đúng ba khóa, kiểu chặt, ≤ 1 MiB, ≤ 5000 mục; nhập trong một giao dịch, chỉ vào bài của giáo viên đang nhập.
- CSV: ô bắt đầu `= + - @ TAB CR LF` có dấu `'`; ghi bằng `csv.writer`.
- `requirements.txt` ghim phiên bản với 163 băm sha256 (`pip-compile --generate-hashes`).
- Kết quả: `test_lab7_data.py` 4 → **62/62**.

## 8. Kiểm thử an toàn (Lab 8) — V10 (kiểm trong mã)
- Bandit: 8 → **0**; ruff: 11 → **0** (cấu hình `ruff.toml`, `tests/` không lint). Triage 18 mục trong `docs/triage.csv`, mỗi mục có kết luận và lý do.
- Fuzz `fuzz/fuzz_validators.py`: 100 000 mẫu, 0 lỗi ngoài ValueError.
- DAST-lite `scripts/dast_lite.py`: khởi động máy chủ thật, 12/12 kiểm tra đạt.
- Cổng CI `.github/workflows/ci.yml`: ruff → bandit → pytest → fuzz → pip-audit → DAST-lite.

## 9. Phát hành và vận hành (Lab 9) — V10 (cấu hình)
- `debug` tắt; khóa từ môi trường; máy chủ nghe `127.0.0.1` mặc định.
- `Dockerfile`: người dùng không đặc quyền, cài bằng `--require-hashes`, dữ liệu ở `/data`.
- CLI `ssctl.py`: `init-db`, `create-user` (mật khẩu qua biến môi trường hoặc getpass), `create-assignment`, `list-users`, `export` và `backup` (0600, không ghi đè), `import-backup`, `audit`, `reset-token`.
- `SECURITY.md` có kế hoạch ứng phó sự cố 5 giai đoạn.
- Kiểm thử chéo (cần nhóm đối tác): **chưa thực hiện**, xem `docs/cross_test.md`.

## 10. Kết quả tổng hợp
| | v0 | v1.0.0 |
|---|---|---|
| Test đạt | 31 / 204 | **204 / 204** |
| Bandit | 8 | 0 |
| Ruff | 11 | 0 |
| Lỗi V01–V16 | 16 mở | 16 đã sửa (theo test) |

Chi tiết và phương pháp: `docs/metrics.md`. Bằng chứng theo lab: `evidence/lab1` … `evidence/lab9`.

## 11. Hạn chế còn lại
- Docker image chưa build được trên máy này (daemon không chạy); `Dockerfile` chưa được kiểm chứng bằng build thật.
- Throttle đăng nhập trong bộ nhớ; không chia sẻ giữa nhiều tiến trình.
- Máy chủ phát triển Flask không dành cho sản xuất.
- Không có quét mã độc cho tệp bài nộp.
- Kiểm thử chéo và buổi bảo vệ cần nhóm đối tác và giảng viên.
