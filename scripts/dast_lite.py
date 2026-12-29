"""DAST nhẹ (Lab 8, Bước 4; Lab 9, Bước 6): khởi động máy chủ thật rồi kiểm tra từ bên ngoài.

Kiểm: header bảo vệ; truy cập ẩn danh (401); SQLi đăng nhập (401); trang lỗi không lộ traceback;
POST thiếu CSRF (400). Chạy từ thư mục starter:  python scripts/dast_lite.py
Thoát 0 nếu mọi kiểm tra đạt.
"""
import http.cookiejar
import os
import re
import secrets
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]


class _LocalCookiePolicy(http.cookiejar.DefaultCookiePolicy):
    """Máy chủ đặt cookie Secure; kiểm thử trên http://127.0.0.1 vẫn gửi lại cookie đó."""

    def return_ok_secure(self, cookie, request):
        return True


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(tmp):
    port = free_port()
    env = dict(os.environ,
               SS_SECRET_KEY=secrets.token_hex(32),
               SS_DB=str(Path(tmp) / "dast.db"),
               SS_UPLOAD_DIR=str(Path(tmp) / "uploads"),
               SS_PORT=str(port), SS_HOST="127.0.0.1", PYTHONUTF8="1")
    proc = subprocess.Popen([sys.executable, "-m", "app"], cwd=TREE, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    base = f"http://127.0.0.1:{port}"
    for _ in range(100):
        try:
            # base luôn là http://127.0.0.1:<cổng> do script tự chọn: không phải URL từ đầu vào ngoài
            urllib.request.urlopen(base + "/login", timeout=1)  # noqa: S310  # nosec B310
            return proc, base
        except (urllib.error.URLError, OSError):
            time.sleep(0.1)
    proc.kill()
    raise RuntimeError("máy chủ không khởi động")


def opener():
    jar = http.cookiejar.CookieJar()
    jar.set_policy(_LocalCookiePolicy())
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def fetch(op, url, data=None):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    try:
        with op.open(url, data=body, timeout=5) as r:
            return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read().decode("utf-8", "replace")


def csrf_for(op, base, path):
    _, _, page = fetch(op, base + path)
    m = re.search(r'name="csrf_token" value="([^"]+)"', page)
    return m.group(1) if m else ""


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    results = []

    def check(name, ok, detail=""):
        results.append(bool(ok))
        print("PASS" if ok else "FAIL", name, detail)

    with tempfile.TemporaryDirectory() as tmp:
        proc, base = start_server(tmp)
        try:
            op = opener()
            status, hdr, _ = fetch(op, base + "/login")
            csp = hdr.get("Content-Security-Policy", "")
            check("CSP có default-src và không unsafe-inline",
                  "default-src" in csp and "unsafe-inline" not in csp)
            check("X-Content-Type-Options: nosniff", hdr.get("X-Content-Type-Options") == "nosniff")
            check("X-Frame-Options: DENY", hdr.get("X-Frame-Options") == "DENY")
            check("Cache-Control: no-store", "no-store" in hdr.get("Cache-Control", ""))

            for path in ("/export", "/admin/users", "/submission/1", "/search?q=a", "/notify?tpl=x"):
                s, _, _ = fetch(op, base + path)
                check(f"ẩn danh {path} → 401", s == 401, f"(nhận {s})")

            token = csrf_for(op, base, "/login")
            s, _, _ = fetch(op, base + "/login", {"name": "' OR '1'='1' --", "pw": "x", "csrf_token": token})
            check("SQLi đăng nhập không vượt qua → 401", s == 401, f"(nhận {s})")

            s, _, body = fetch(op, base + "/no-such-page")
            check("trang 404 không lộ traceback",
                  s == 404 and "Traceback" not in body and "Werkzeug" not in body, f"(nhận {s})")

            s, _, _ = fetch(op, base + "/login", {"name": "x", "pw": "x"})
            check("POST thiếu CSRF → 400", s == 400, f"(nhận {s})")
        finally:
            proc.kill()
            proc.wait(timeout=10)

    passed = sum(results)
    print(f"DAST-lite: {passed}/{len(results)} đạt")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
