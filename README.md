# SafeSubmit v1.0.0 — starter (đã sửa V01–V16)

Ứng dụng nộp và chấm bài sau khi hoàn thành Lab 1–9. Hướng dẫn lab: `../labs/`.

```powershell
# Cài đặt (cần Python 3.11+)
python -m pip install --require-hashes -r requirements.txt
python -m pip install -r requirements-dev.txt

# Khóa bí mật bắt buộc (≥ 32 ký tự)
$env:SS_SECRET_KEY = "<chuỗi ngẫu nhiên dài>"

# Chạy máy chủ (chỉ 127.0.0.1)
python -m app

# Kiểm thử và cổng chất lượng
python -m pytest -q
ruff check .
bandit -ll -ii -r app ssctl.py
python fuzz/fuzz_validators.py 100000
python scripts/dast_lite.py
```

CLI vận hành:
```powershell
python ssctl.py init-db
python ssctl.py create-user teach1 --role teacher --password-env SS_PW
python ssctl.py audit --limit 20
```

Tài liệu: `REPORT.md` (báo cáo), `SECURE_CODING.md`, `SECURITY.md`, `docs/`, `evidence/`.
Test trong `tests/` là bộ chung của đề tài; `tests/conftest.py` là adapter của nhóm.
