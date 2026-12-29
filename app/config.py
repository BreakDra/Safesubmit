"""Cấu hình từ biến môi trường.

Lab 5 (V11): khóa bí mật BẮT BUỘC từ môi trường, tối thiểu 32 ký tự; không có giá trị mặc định.
Lab 5: cờ cookie phiên HttpOnly, Secure, SameSite=Lax.
Lab 9: đường dẫn vận hành (SS_DB, SS_UPLOAD_DIR, SS_DATA_DIR); máy chủ chỉ nghe 127.0.0.1 mặc định.
"""
import os

MIB = 1024 * 1024
MAX_UPLOAD_BYTES = 5 * MIB          # Lab 6 (V13): cỡ một tệp bài nộp
MAX_REQUEST_BYTES = 6 * MIB         # Lab 6: cỡ cả yêu cầu multipart; vượt → 413
MAX_BACKUP_BYTES = 1 * MIB          # Lab 7 (V08): cỡ tệp sao lưu JSON
MAX_BACKUP_ITEMS = 5000             # Lab 7: số mục tối đa trong sao lưu
MAX_ZIP_UNPACKED_BYTES = 20 * MIB   # Lab 6: chống bom giải nén
MAX_ZIP_RATIO = 100                 # Lab 6: tỉ lệ nén tối đa
MAX_ATTEMPTS = 3                    # Lab 6 (V12): số bài nộp tối đa mỗi sinh viên mỗi bài
LOGIN_FAILS_LIMIT = 5               # Lab 5: chặn dò mật khẩu
LOGIN_WINDOW_S = 600
RESET_TTL_S = 3600                  # Lab 5: token đặt lại hết hạn sau 1 giờ
MIN_SECRET_LEN = 32


class ConfigError(RuntimeError):
    """Cấu hình thiếu hoặc không an toàn; ứng dụng không khởi động."""


def build_config(env=None):
    env = os.environ if env is None else env
    key = env.get("SS_SECRET_KEY", "")
    if len(key) < MIN_SECRET_LEN:
        raise ConfigError("SS_SECRET_KEY bắt buộc và phải có ít nhất 32 ký tự")
    return {
        "SECRET_KEY": key,
        "SS_DB": os.path.abspath(env.get("SS_DB", "safesubmit.db")),
        "SS_UPLOAD_DIR": os.path.abspath(env.get("SS_UPLOAD_DIR", "uploads")),
        "SS_DATA_DIR": os.path.abspath(env.get("SS_DATA_DIR", ".")),
        "SESSION_COOKIE_SECURE": True,
        "SESSION_COOKIE_HTTPONLY": True,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "PREFERRED_URL_SCHEME": "https",
        "MAX_CONTENT_LENGTH": MAX_REQUEST_BYTES,
        "TEMPLATES_AUTO_RELOAD": False,
    }
