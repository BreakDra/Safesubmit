"""Lỗi nghiệp vụ; app/__init__.py ánh xạ sang mã HTTP (404, 409, 429). ValidationError ở validators.py."""


class NotFoundError(LookupError):
    """Tài nguyên không tồn tại hoặc không thuộc quyền → 404 (không lộ sự tồn tại)."""


class LimitReachedError(Exception):
    """Đã đủ số bài nộp tối đa cho bài tập → 429 (Lab 6, V12)."""


class ConflictError(Exception):
    """Xung đột khóa lạc quan khi chấm → 409 (Lab 6)."""
