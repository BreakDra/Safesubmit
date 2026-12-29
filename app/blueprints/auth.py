"""Đăng ký, đăng nhập, đăng xuất, đặt lại mật khẩu (FR01)."""
import logging

from flask import Blueprint, current_app, g, redirect, render_template, request, session, url_for

from .. import services
from ..db import audit, get_db, tx
from ..security import roles
from ..validators import log_safe

bp = Blueprint("auth", __name__)
log = logging.getLogger("safesubmit")


@bp.get("/")
def home():
    if g.get("user"):
        return redirect(url_for("assignments.index"), 303)
    return redirect(url_for("auth.login_form"), 303)


@bp.get("/login")
def login_form():
    return render_template("form.html", title="Đăng nhập", action=url_for("auth.login"),
                           fields=[{"name": "name", "label": "Tên đăng nhập"},
                                   {"name": "pw", "label": "Mật khẩu", "type": "password"}],
                           submit="Đăng nhập", multipart=False)


@bp.post("/login")
def login():
    name = request.form.get("name", "")[:200]
    pw = request.form.get("pw", "")[:1000]
    throttle = current_app.extensions["throttle"]
    key = name.lower()
    if throttle.locked(key):
        log.warning("login throttled user=%s", log_safe(name))
        return "too many attempts", 429
    db = get_db()
    row = services.authenticate(db, name, pw)
    if row is None:
        throttle.fail(key)
        log.warning("login failed user=%s", log_safe(name))
        with tx(db):
            audit(db, None, "login_failed", name)
        return "bad credentials", 401                 # thông báo chung (Lab 5)
    throttle.reset(key)
    session.clear()                                   # chống cố định phiên (Lab 5)
    session["uid"] = row["id"]
    with tx(db):
        audit(db, row["id"], "login_ok", "")
    return redirect(url_for("assignments.index"), 303)


@bp.post("/logout")
@roles()
def logout():
    session.clear()
    return redirect(url_for("auth.login_form"), 303)


@bp.get("/register")
def register_form():
    return render_template("form.html", title="Đăng ký", action=url_for("auth.register"),
                           fields=[{"name": "name", "label": "Tên đăng nhập"},
                                   {"name": "pw", "label": "Mật khẩu (12–128 ký tự)", "type": "password"}],
                           submit="Đăng ký", multipart=False)


@bp.post("/register")
def register():
    services.create_user(get_db(), request.form.get("name", ""), request.form.get("pw", ""), "student")
    return render_template("message.html", title="Đăng ký", message="Đăng ký thành công. Hãy đăng nhập.")


@bp.get("/reset")
def reset_form():
    return render_template("form.html", title="Đặt lại mật khẩu", action=url_for("auth.reset"),
                           fields=[{"name": "token", "label": "Token đặt lại"},
                                   {"name": "pw", "label": "Mật khẩu mới", "type": "password"}],
                           submit="Đặt lại", multipart=False)


@bp.post("/reset")
def reset():
    services.redeem_reset(get_db(), request.form.get("token", ""), request.form.get("pw", ""))
    return render_template("message.html", title="Đặt lại mật khẩu",
                           message="Đã đổi mật khẩu. Hãy đăng nhập lại.")
