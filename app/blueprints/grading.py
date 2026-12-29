"""Chấm điểm, tìm kiếm, xuất CSV, sao lưu và nhập lại (FR05, FR06, FR08)."""
from flask import Blueprint, Response, abort, g, render_template, request

from .. import services
from ..config import MAX_BACKUP_BYTES
from ..dataio import dump_backup, export_csv, parse_backup
from ..db import get_db
from ..security import roles
from ..validators import parse_int

bp = Blueprint("grading", __name__)


@bp.post("/grade/<int:sid>")
@roles("teacher")
def grade(sid):
    version_text = request.form.get("version", "").strip()
    version = parse_int(version_text, 0, 10**9) if version_text else None   # khóa lạc quan (tùy chọn)
    services.grade(get_db(), g.user, sid, request.form.get("score", ""),
                   request.form.get("feedback", ""), version)
    return "graded", 200


@bp.get("/search")
@roles("teacher")
def search():
    q = request.args.get("q", "")
    rows = services.search(get_db(), g.user, q)
    return render_template("table.html", title="Kết quả tìm kiếm",
                           headers=["Mã bài nộp", "Sinh viên", "Bài tập"],
                           rows=[[r["id"], r["student"], r["title"]] for r in rows],
                           form=None, note="Từ khóa: " + q)


@bp.get("/export")
@roles("teacher")
def export():
    text = export_csv(services.export_rows(get_db(), g.user))
    return Response(text, mimetype="text/csv",
                    headers={"Content-Disposition": "attachment; filename=scores.csv"})


@bp.get("/backup")
@roles("teacher")
def backup():
    data = dump_backup(services.backup_rows(get_db(), g.user))
    return Response(data, mimetype="application/json",
                    headers={"Content-Disposition": "attachment; filename=backup.json"})


@bp.post("/import")
@roles("teacher")
def import_backup():
    upload = request.files.get("backup")
    if upload is None:
        abort(400)
    data = upload.read(MAX_BACKUP_BYTES + 1)
    items = parse_backup(data)
    n = services.import_backup(get_db(), g.user, items)
    return "imported %d items" % n, 200
