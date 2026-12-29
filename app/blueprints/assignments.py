"""Bài tập (FR02) và thông báo mẫu /notify (Lab 3: V16)."""
from flask import Blueprint, Response, g, redirect, render_template, request, url_for

from .. import services
from ..db import get_db
from ..security import roles
from ..validators import render_notice, text_block

bp = Blueprint("assignments", __name__)


@bp.get("/assignments")
@roles("student", "teacher")
def index():
    rows = services.list_assignments(get_db(), g.user)
    return render_template("table.html", title="Bài tập",
                           headers=["Mã", "Tiêu đề", "Điểm tối đa"],
                           rows=[[r["id"], r["title"], r["max_score"]] for r in rows],
                           form=({"action": url_for("assignments.create"),
                                  "fields": [{"name": "title", "label": "Tiêu đề"},
                                             {"name": "max_score", "label": "Điểm tối đa"}],
                                  "submit": "Tạo bài tập"}
                                 if g.user["role"] == "teacher" else None),
                           note=None)


@bp.post("/assignments")
@roles("teacher")
def create():
    services.create_assignment(get_db(), g.user, request.form.get("title", ""),
                               request.form.get("max_score", ""))
    return redirect(url_for("assignments.index"), 303)


@bp.get("/assignments/<int:aid>/notice")
@roles("teacher")
def notice_form(aid):
    row = services.owned_assignment(get_db(), g.user, aid)
    return render_template("notice.html", title="Mẫu thông báo", aid=aid, tpl=row["tpl"])


@bp.post("/assignments/<int:aid>/notice")
@roles("teacher")
def notice_update(aid):
    services.set_notice(get_db(), g.user, aid, request.form.get("tpl", ""))
    return redirect(url_for("assignments.index"), 303)


@bp.get("/notify")
@roles()
def notify():
    tpl = text_block(request.args.get("tpl", "Xin chào, $name"), 500)
    # text/plain: không bao giờ hiển thị như HTML (chống XSS)
    return Response(render_notice(tpl, g.user["name"]), mimetype="text/plain")
