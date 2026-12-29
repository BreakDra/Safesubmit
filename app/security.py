"""Băm mật khẩu, CSRF, nạp người dùng, phân quyền, chống dò mật khẩu (Lab 5)."""
import hashlib
import hmac
import logging
import re
import secrets
import threading
import time
from functools import wraps

from flask import abort, g, session, request
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db

log = logging.getLogger("safesubmit")
_LEGACY_MD5 = re.compile(r"[0-9a-f]{32}")
# Băm giả để cân bằng thời gian khi tài khoản không tồn tại (Lab 5, Bước 1)
_DUMMY_HASH = generate_password_hash("khong-phai-mat-khau-that", method="scrypt")


def hash_password(pw):
    return generate_password_hash(pw, method="scrypt")


def verify_password(stored, pw):
    """Trả (đúng_mật_khẩu, cần_băm_lại). MD5 cũ chỉ được chấp nhận để di trú (V03)."""
    if _LEGACY_MD5.fullmatch(stored or ""):
        # MD5 chỉ dùng để so sánh di trú, không dùng để lưu mới.
        digest = hashlib.md5(pw.encode("utf-8"), usedforsecurity=False).hexdigest()
        ok = hmac.compare_digest(digest.encode(), stored.encode())
        return ok, ok
    try:
        return check_password_hash(stored, pw), False
    except ValueError:
        return False, False


def dummy_verify(pw):
    check_password_hash(_DUMMY_HASH, pw)


def csrf_token():
    tok = session.get("csrf")
    if not tok:
        tok = secrets.token_urlsafe(32)
        session["csrf"] = tok
    return tok


def csrf_protect():
    """Chạy trước mọi POST: thiếu hoặc sai token → 400 (Lab 5, V06)."""
    if request.method != "POST":
        return
    sent = request.form.get("csrf_token", "") or request.headers.get("X-CSRF-Token", "")
    expected = session.get("csrf", "")
    if not expected or not sent or not hmac.compare_digest(sent.encode(), expected.encode()):
        abort(400)


def load_user():
    """Nạp người dùng từ DB mỗi request; tài khoản bị khóa mất phiên ngay (Lab 5)."""
    g.user = None
    uid = session.get("uid")
    if uid is None:
        return
    row = get_db().execute("SELECT id, name, role, active FROM users WHERE id=?", (uid,)).fetchone()
    if row is None or not row["active"]:
        session.clear()
        return
    g.user = {"id": row["id"], "name": row["name"], "role": row["role"]}


def roles(*allowed):
    """Chưa đăng nhập → 401; sai vai trò → 403. Không có vai trò → chỉ cần đăng nhập."""
    def deco(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = g.get("user")
            if user is None:
                abort(401)
            if allowed and user["role"] not in allowed:
                abort(403)
            return fn(*args, **kwargs)
        return wrapper
    return deco


class LoginThrottle:
    """Đếm lỗi đăng nhập theo tên; khóa `window` giây sau `limit` lần sai (Lab 5)."""

    def __init__(self, limit, window):
        self.limit, self.window = limit, window
        self._fails = {}
        self._lock = threading.Lock()

    def _recent(self, key, now):
        times = [t for t in self._fails.get(key, []) if now - t < self.window]
        self._fails[key] = times
        return times

    def locked(self, key):
        with self._lock:
            return len(self._recent(key, time.monotonic())) >= self.limit

    def fail(self, key):
        with self._lock:
            now = time.monotonic()
            self._recent(key, now).append(now)

    def reset(self, key):
        with self._lock:
            self._fails.pop(key, None)
