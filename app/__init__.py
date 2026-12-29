"""Nhà máy ứng dụng SafeSubmit (Lab 2: tách module; Lab 4: header bảo vệ; Lab 4: trang lỗi chung)."""
import html
import logging

from flask import Flask, Response
from werkzeug.exceptions import HTTPException

from .config import LOGIN_FAILS_LIMIT, LOGIN_WINDOW_S, build_config
from .db import close_db, init_db
from .errors import ConflictError, LimitReachedError, NotFoundError
from .security import LoginThrottle, csrf_protect, csrf_token, load_user
from .validators import ValidationError

log = logging.getLogger("safesubmit")

CSP = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
       "form-action 'self'; frame-ancestors 'none'; base-uri 'none'")


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.update(build_config())          # ném lỗi nếu thiếu SS_SECRET_KEY (Lab 5)
    if overrides:
        app.config.update(overrides)
    import os
    os.makedirs(app.config["SS_UPLOAD_DIR"], mode=0o700, exist_ok=True)   # ngoài static/ (Lab 2)
    init_db(app.config["SS_DB"])
    app.extensions["throttle"] = LoginThrottle(LOGIN_FAILS_LIMIT, LOGIN_WINDOW_S)

    app.jinja_env.globals["csrf_token"] = csrf_token
    app.before_request(csrf_protect)
    app.before_request(load_user)
    app.teardown_appcontext(close_db)

    from .blueprints import admin, assignments, auth, grading, submissions
    for bp in (auth.bp, assignments.bp, submissions.bp, grading.bp, admin.bp):
        app.register_blueprint(bp)

    @app.after_request
    def security_headers(resp):
        resp.headers["Content-Security-Policy"] = CSP
        resp.headers["X-Content-Type-Options"] = "nosniff"
        resp.headers["X-Frame-Options"] = "DENY"
        resp.headers["Referrer-Policy"] = "no-referrer"
        resp.headers["Cache-Control"] = "no-store"
        return resp

    def _plain(status, message):
        body = ("<!doctype html><html lang=\"vi\"><head><meta charset=\"utf-8\">"
                "<title>Lỗi</title></head><body><h1>Lỗi %d</h1><p>%s</p></body></html>"
                % (status, html.escape(message)))
        return Response(body, status=status, mimetype="text/html")

    @app.errorhandler(ValidationError)
    def _validation(exc):
        return _plain(400, str(exc))

    @app.errorhandler(NotFoundError)
    def _notfound(exc):
        return _plain(404, "Không tìm thấy tài nguyên.")

    @app.errorhandler(LimitReachedError)
    def _limit(exc):
        return _plain(429, "Đã đạt giới hạn số lần nộp.")

    @app.errorhandler(ConflictError)
    def _conflict(exc):
        return _plain(409, "Dữ liệu đã thay đổi bởi người khác; hãy tải lại trang.")

    @app.errorhandler(HTTPException)
    def _http(exc):
        # Chỉ trả mã và tên chuẩn, không trả mô tả nội bộ (Lab 4: không lộ lỗi)
        return _plain(exc.code or 500, exc.name)

    @app.errorhandler(Exception)
    def _unexpected(exc):
        log.exception("internal error")
        return _plain(500, "Lỗi máy chủ.")

    return app
