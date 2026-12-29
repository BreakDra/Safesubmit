# Chỉ số (Tuần 10) — SafeSubmit v0 → v1.0.0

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

## Lỗi đã sửa theo lab (test chuyển đỏ → xanh)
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

## Hồi cứu (Tuần 10)
- **Sửa sai lần đầu:** (1) `exception` của dịch vụ bị định nghĩa lặp ở hai nơi nên trình xử lý lỗi không khớp (ra 500 thay vì 404/409/429); sửa bằng một nguồn `app/errors.py`. (2) Audit nhận nguyên dict người dùng thay vì mã số; sửa trong `audit()`. (3) Console Windows cp1252 làm `ssctl` và fuzz lỗi khi in tiếng Việt; sửa bằng `reconfigure(encoding="utf-8")`.
- **Đánh đổi:** throttle trong bộ nhớ; scrypt làm chậm đăng nhập hàng loạt (xem ADR-1).

## Bảo vệ (Tuần 10)
Mỗi thành viên giải thích một lỗi từ payload đến dòng sửa: dùng `docs/exploits_v0.md` (E1–E10) và `docs/requirements.md`. Buổi bảo vệ thực hiện trực tiếp với nhóm — không do tài liệu này thay thế.
