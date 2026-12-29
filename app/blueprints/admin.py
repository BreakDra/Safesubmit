"""Quản trị tài khoản và nhật ký audit (FR09). Chỉ admin; admin không xem bài nộp."""
from flask import Blueprint, g, redirect, render_template, request, url_for

from .. import services
from ..db import get_db
from ..security import roles

bp = Blueprint("admin", __name__)


@bp.get("/admin/users")
@roles("admin")
def users():
    rows = services.list_users(get_db())
    return render_template("table.html", title="Tài khoản",
                           headers=["Mã", "Tên", "Vai trò", "Đang hoạt động", "Quản lý"],
                           rows=[[r["id"], r["name"], r["role"], "có" if r["active"] else "không",
                                  url_for("admin.manage", uid=r["id"])] for r in rows],
                           form={"action": url_for("admin.create_user"),
                                 "fields": [{"name": "name", "label": "Tên đăng nhập"},
                                            {"name": "pw", "label": "Mật khẩu ban đầu", "type": "password"},
                                            {"name": "role", "label": "Vai trò (student/teacher/admin)"}],
                                 "submit": "Tạo tài khoản"},
                           note=None)


@bp.post("/admin/users")
@roles("admin")
def create_user():
    services.create_user(get_db(), request.form.get("name", ""), request.form.get("pw", ""),
                         request.form.get("role", ""), actor=g.user)
    return redirect(url_for("admin.users"), 303)


@bp.get("/admin/users/<int:uid>")
@roles("admin")
def manage(uid):
    row = services.get_user(get_db(), uid)
    return render_template("manage.html", title="Quản lý tài khoản", u=row)


@bp.post("/admin/users/<int:uid>/active")
@roles("admin")
def set_active(uid):
    services.set_active(get_db(), g.user, uid, request.form.get("active") == "1")
    return redirect(url_for("admin.users"), 303)


@bp.post("/admin/users/<int:uid>/reset")
@roles("admin")
def reset(uid):
    token = services.issue_reset(get_db(), g.user, uid)
    return render_template("token.html", title="Token đặt lại", token=token)


@bp.get("/admin/audit")
@roles("admin")
def audit_log():
    rows = services.audit_events(get_db())
    return render_template("table.html", title="Nhật ký audit",
                           headers=["Thời gian", "Tác nhân (mã)", "Sự kiện", "Chi tiết"],
                           rows=[[r["ts"], "" if r["actor"] is None else r["actor"], r["event"], r["detail"]]
                                 for r in rows], form=None, note="200 sự kiện gần nhất")
