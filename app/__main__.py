"""Chạy máy chủ: python -m app. Chỉ nghe 127.0.0.1 mặc định; không bật debug (Lab 9, V10)."""
import os

from . import create_app

app = create_app()

if __name__ == "__main__":
    app.run(
        host=os.environ.get("SS_HOST", "127.0.0.1"),
        port=int(os.environ.get("SS_PORT", "8000")),
        debug=False,
    )
