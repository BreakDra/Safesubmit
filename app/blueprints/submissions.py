"""Nộp bài, xem bài, tải tệp, danh sách có phân trang (FR03, FR04, FR07)."""
from flask import Blueprint, abort, current_app, g, render_template, request, send_from_directory, url_for

from .. import services
from ..config import MAX_UPLOAD_BYTES
from ..db import get_db
from ..security import roles
from ..validators import parse_int

bp = Blueprint("submissions", __name__)


@bp.route("/submit/<int:aid>", methods=["GET", "POST"])
@roles("student")
def submit(aid):
    db = get_db()
    if request.method == "GET":
        services.get_assignment(db, aid)
        return render_template("form.html", title="Nộp bài", action=url_for("submissions.submit", aid=aid),
                               fields=[{"name": "file", "label": "Tệp (.pdf .zip .txt .py, ≤ 5 MiB)", "type": "file"},
                                       {"name": "comment", "label": "Ghi chú"}],
                               submit="Nộp", multipart=True)
    upload = request.files.get("file")
    if upload is None:
        abort(400)
    data = upload.read(MAX_UPLOAD_BYTES + 1)     # đọc có trần; check_upload từ chối nếu vượt
    services.submit(db, current_app.config["SS_UPLOAD_DIR"], g.user, aid,
                    upload.filename or "", data, request.form.get("comment", ""))
    return render_template("message.html", title="Nộp bài", message="Đã lưu bài nộp.")


@bp.get("/my")
@roles("student")
def my():
    rows = services.student_submissions(get_db(), g.user["id"])
    return render_template("table.html", title="Bài nộp của tôi",
                           headers=["Mã", "Bài tập", "Tệp", "Điểm", "Lần"],
                           rows=[[r["id"], r["title"], r["filename"],
                                  "chưa chấm" if r["score"] is None else r["score"], r["attempt_no"]]
                                 for r in rows], form=None, note=None)


@bp.get("/submission/<int:sid>")
@roles("student", "teacher")
def view(sid):
    row = services.get_submission_for(get_db(), g.user, sid)
    if row is None:
        abort(404)
    return render_template("submission.html", title="Bài nộp", s=row)


@bp.get("/download/<int:sid>")
@roles("student", "teacher")
def download(sid):
    row = services.get_submission_for(get_db(), g.user, sid)
    if row is None or not row["stored_name"]:
        abort(404)
    return send_from_directory(current_app.config["SS_UPLOAD_DIR"], row["stored_name"],
                               as_attachment=True, download_name=row["filename"])


@bp.get("/submissions")
@roles("teacher")
def listing():
    page = parse_int(request.args.get("page", "1"), 1, 100000)
    size = parse_int(request.args.get("size", "20"), 1, 100)
    rows = services.list_submissions(get_db(), g.user, page, size)
    return render_template("table.html", title="Bài nộp trong lớp",
                           headers=["Mã", "Sinh viên", "Bài tập", "Điểm"],
                           rows=[[r["id"], r["student"], r["title"],
                                  "chưa chấm" if r["score"] is None else r["score"]] for r in rows],
                           form=None, note="Trang %d, %d mục." % (page, size))
