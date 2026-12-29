# SECURITY.md — Chính sách bảo mật và kế hoạch ứng phó (SafeSubmit v1.0.0)

## 1. Phạm vi và cảnh báo triển khai
- SafeSubmit là bài tập lớp học. **Không triển khai ra Internet mà không có reverse proxy TLS, quản trị khóa và sao lưu.**
- Máy chủ phát triển Flask (`python -m app`) không dành cho sản xuất; khi triển khai thật cần WSGI server (ví dụ gunicorn) sau proxy TLS. Hạn chế này ghi trong `docs/design.md` (mục 6, dòng "Máy chủ phát triển").
- Image Docker chạy người dùng `ss` (UID 10001), không đặc quyền; dữ liệu ở `/data` (quyền 0700); chỉ publish cổng cho `127.0.0.1`.

## 2. Cấu hình an toàn bắt buộc
| Thiết lập | Giá trị | Cách đặt |
|---|---|---|
| `SS_SECRET_KEY` | ≥ 32 ký tự ngẫu nhiên, không commit | biến môi trường; thiếu → ứng dụng không khởi động |
| `SS_HOST` | `127.0.0.1` (mặc định) | chỉ đổi `0.0.0.0` trong container, kèm `-p 127.0.0.1:…` |
| Cookie phiên | HttpOnly, Secure, SameSite=Lax | mặc định, không tắt được qua cấu hình |
| Debug | Tắt | mã nguồn không có `debug=True` (kiểm bằng test) |

## 3. Báo cáo lỗ hổng
Báo cho nhóm qua kênh của lớp (trưởng nhóm). Ghi: payload, bước tái hiện, phiên bản (tag), tác động. Không công khai khai thác trước khi nhóm vá và kiểm bằng test hồi quy. Không thử nghiệm trên máy chủ không thuộc nhóm.

## 4. Kế hoạch ứng phó sự cố (ngắn)
| Giai đoạn | Việc cần làm | Công cụ |
|---|---|---|
| Phát hiện | Xem nhật ký: `login_failed` tăng bất thường, `login throttled`, `grade` ngoài giờ, `import` lạ | `ssctl audit --limit 200`; trang `/admin/audit` |
| Khoanh vùng | Khóa tài khoản nghi ngờ | trang `/admin/users/<id>` → Khóa; hoặc cơ sở dữ liệu |
| Ngăn chặn | Đổi `SS_SECRET_KEY` (vô hiệu hóa mọi phiên hiện có); cấp lại token đặt lại cho tài khoản bị ảnh hưởng | khởi động lại với khóa mới; `ssctl reset-token --user <tên>` |
| Khôi phục | Khôi phục CSDL và thư mục `uploads` từ bản sao lưu gần nhất; kiểm `ssctl list-users` | `ssctl import-backup` cho điểm; sao lưu tệp hệ thống |
| Rút kinh nghiệm | Ghi vào `docs/risk_register.csv`; thêm test hồi quy trước khi vá | `pytest`, `scripts/dast_lite.py` |

Thời gian mục tiêu: khoanh vùng trong 1 giờ kể từ khi phát hiện; khôi phục điểm trong 1 ngày học.

## 5. Điểm cần nhớ
- Sao lưu JSON chỉ chứa điểm; không chứa mật khẩu hay tệp bài nộp. Tệp `/export` và sao lưu được tạo quyền 0600 bởi `ssctl`.
- Token đặt lại chỉ hiển thị một lần; CSDL chỉ lưu băm sha256.
