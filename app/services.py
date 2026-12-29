"""Nghiệp vụ SafeSubmit (Lab 2 tách khỏi route). Mọi truy vấn có điều kiện sở hữu nằm trong SQL (Lab 5, V05)."""
import hashlib
import os
import secrets
import sqlite3
import time

import contextlib

from .config import MAX_ATTEMPTS, RESET_TTL_S
from .db import audit, tx
from .errors import ConflictError, LimitReachedError, NotFoundError
from .security import dummy_verify, hash_password, verify_password
from .uploads import check_upload, save_new_file
from .validators import (
    ValidationError, like_escape, parse_int, parse_score, password, text_block, title, username,
)


ROLES = ("student", "teacher", "admin")
DEFAULT_TPL = "Xin chào, $name"
_SUBMISSION_BASE = (
    "SELECT s.id, s.aid, s.uid, s.filename, s.stored_name, s.comment, s.score, s.feedback, "
    "s.version, s.attempt_no, a.title, a.max_score, a.teacher_id, u.name AS student "
    "FROM submissions s JOIN assignments a ON a.id = s.aid JOIN users u ON u.id = s.uid"
)


# ---------- tài khoản ----------

def create_user(conn, name, pw, role, actor=None):
    name = username(name)
    pw = password(pw)
    if role not in ROLES:
        raise ValidationError("vai trò không hợp lệ")
    pw_hash = hash_password(pw)           # băm ngoài giao dịch để không giữ khóa ghi lâu
    try:
        with tx(conn):
            uid = conn.execute(
                "INSERT INTO users(name, pw, role) VALUES(?,?,?)", (name, pw_hash, role)
            ).lastrowid
            audit(conn, actor, "user_create", f"{name} role={role}")
    except sqlite3.IntegrityError as exc:
        raise ValidationError("tên đăng nhập đã tồn tại") from exc
    return uid


def authenticate(conn, name, pw):
    """Trả hàng người dùng nếu đúng; None nếu sai (thông báo chung, Lab 5)."""
    row = conn.execute(
        "SELECT id, name, pw, role, active FROM users WHERE name=?", (name,)
    ).fetchone()
    if row is None or not row["active"]:
        dummy_verify(pw)                  # cân bằng thời gian với trường hợp đúng tên
        return None
    ok, upgrade = verify_password(row["pw"], pw)
    if not ok:
        return None
    if upgrade:                           # di trú MD5 → scrypt (Lab 5, Bước 1)
        with tx(conn):
            conn.execute("UPDATE users SET pw=? WHERE id=?", (hash_password(pw), row["id"]))
    return row


def list_users(conn):
    return conn.execute("SELECT id, name, role, active FROM users ORDER BY id").fetchall()


def set_active(conn, actor, uid, active):
    if actor is not None and actor["id"] == uid and not active:
        raise ValidationError("không thể tự khóa tài khoản của mình")
    with tx(conn):
        cur = conn.execute("UPDATE users SET active=? WHERE id=?", (1 if active else 0, uid))
        if cur.rowcount != 1:
            raise NotFoundError
        audit(conn, actor["id"] if actor else None, "admin_set_active",
              f"uid={uid} active={int(bool(active))}")


def issue_reset(conn, actor, uid):
    """Cấp token đặt lại một lần; chỉ lưu băm sha256, hết hạn sau 1 giờ (Lab 5, Bước 5)."""
    if conn.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone() is None:
        raise NotFoundError
    token = secrets.token_urlsafe(24)
    digest = hashlib.sha256(token.encode()).hexdigest()
    with tx(conn):
        conn.execute(
            "INSERT INTO reset_tokens(uid, token_hash, expires, used) VALUES(?,?,?,0)",
            (uid, digest, int(time.time()) + RESET_TTL_S),
        )
        audit(conn, actor["id"] if actor else None, "admin_reset_token", f"uid={uid}")
    return token


def redeem_reset(conn, token, pw):
    pw = password(pw)
    pw_hash = hash_password(pw)
    digest = hashlib.sha256(token.encode()).hexdigest()
    with tx(conn):
        row = conn.execute(
            "SELECT id, uid FROM reset_tokens WHERE token_hash=? AND used=0 AND expires>?",
            (digest, int(time.time())),
        ).fetchone()
        if row is None:
            raise ValidationError("token không hợp lệ hoặc đã hết hạn")
        conn.execute("UPDATE reset_tokens SET used=1 WHERE id=?", (row["id"],))
        conn.execute("UPDATE users SET pw=? WHERE id=?", (pw_hash, row["uid"]))
        audit(conn, row["uid"], "password_reset", "")


def audit_events(conn, limit=200):
    return conn.execute(
        "SELECT ts, actor, event, detail FROM audit ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()


# ---------- bài tập ----------

def create_assignment(conn, teacher, title_text, max_score_text):
    t = title(title_text)
    m = parse_int(max_score_text, 1, 1000)
    with tx(conn):
        aid = conn.execute(
            "INSERT INTO assignments(title, max_score, tpl, teacher_id) VALUES(?,?,?,?)",
            (t, m, DEFAULT_TPL, teacher["id"]),
        ).lastrowid
        audit(conn, teacher["id"], "assignment_create", f"aid={aid}")
    return aid


def list_assignments(conn, user):
    if user["role"] == "teacher":
        return conn.execute(
            "SELECT id, title, max_score FROM assignments WHERE teacher_id=? ORDER BY id",
            (user["id"],),
        ).fetchall()
    return conn.execute("SELECT id, title, max_score FROM assignments ORDER BY id").fetchall()


def get_assignment(conn, aid):
    row = conn.execute("SELECT id, title, max_score, tpl, teacher_id FROM assignments WHERE id=?",
                       (aid,)).fetchone()
    if row is None:
        raise NotFoundError
    return row


def owned_assignment(conn, teacher, aid):
    row = conn.execute("SELECT id, title, max_score, tpl, teacher_id FROM assignments "
                       "WHERE id=? AND teacher_id=?", (aid, teacher["id"])).fetchone()
    if row is None:
        raise NotFoundError
    return row


def set_notice(conn, teacher, aid, tpl_text):
    owned_assignment(conn, teacher, aid)
    tpl = text_block(tpl_text, 500)
    with tx(conn):
        conn.execute("UPDATE assignments SET tpl=? WHERE id=?", (tpl, aid))
        audit(conn, teacher["id"], "notice_update", f"aid={aid}")


# ---------- bài nộp ----------

def submit(conn, upload_dir, user, aid, filename, data, comment):
    """Nộp bài: kiểm tệp trước; đếm, ghi tệp và chèn trong MỘT giao dịch (Lab 6, V07/V12)."""
    get_assignment(conn, aid)
    ext = check_upload(filename, data)
    comment = text_block(comment, 1000)
    stored, path = None, None
    try:
        with tx(conn):
            n = conn.execute(
                "SELECT COUNT(*) FROM submissions WHERE aid=? AND uid=?", (aid, user["id"])
            ).fetchone()[0]
            if n >= MAX_ATTEMPTS:
                raise LimitReachedError
            stored, path = save_new_file(upload_dir, ext, data)
            sid = conn.execute(
                "INSERT INTO submissions(aid, uid, attempt_no, filename, stored_name, comment) "
                "VALUES(?,?,?,?,?,?)",
                (aid, user["id"], n + 1, filename, stored, comment),
            ).lastrowid
            audit(conn, user["id"], "submit", f"sid={sid} aid={aid}")
    except BaseException:
        if path is not None:
            with contextlib.suppress(OSError):
                os.unlink(path)
        raise
    return sid


def student_submissions(conn, uid):
    return conn.execute(
        "SELECT s.id, a.title, s.filename, s.score, s.attempt_no FROM submissions s "
        "JOIN assignments a ON a.id = s.aid WHERE s.uid=? ORDER BY s.id", (uid,)
    ).fetchall()


def get_submission_for(conn, user, sid):
    """Điều kiện sở hữu nằm TRONG truy vấn: sinh viên chỉ bài của mình; giáo viên chỉ lớp mình (Lab 5)."""
    if user["role"] == "student":
        return conn.execute(_SUBMISSION_BASE + " WHERE s.id=? AND s.uid=?",
                            (sid, user["id"])).fetchone()
    return conn.execute(_SUBMISSION_BASE + " WHERE s.id=? AND a.teacher_id=?",
                        (sid, user["id"])).fetchone()


def grade(conn, teacher, sid, score_text, feedback, version=None):
    row = get_submission_for(conn, teacher, sid)
    if row is None:
        raise NotFoundError
    score = parse_score(score_text, row["max_score"])
    fb = text_block(feedback, 2000)
    with tx(conn):
        if version is None:
            cur = conn.execute(
                "UPDATE submissions SET score=?, feedback=?, version=version+1 WHERE id=?",
                (score, fb, sid))
        else:
            cur = conn.execute(
                "UPDATE submissions SET score=?, feedback=?, version=version+1 "
                "WHERE id=? AND version=?", (score, fb, sid, version))
        if cur.rowcount != 1:
            raise ConflictError          # khóa lạc quan: bản đọc đã cũ (Lab 6)
        audit(conn, teacher["id"], "grade", f"sid={sid} score={score}")
    return score


def list_submissions(conn, teacher, page, size):
    return conn.execute(
        "SELECT s.id, u.name AS student, a.title, s.score FROM submissions s "
        "JOIN users u ON u.id = s.uid JOIN assignments a ON a.id = s.aid "
        "WHERE a.teacher_id=? ORDER BY s.id LIMIT ? OFFSET ?",
        (teacher["id"], size, (page - 1) * size),
    ).fetchall()


def search(conn, teacher, q_text):
    q = text_block(q_text, 100)
    pattern = "%" + like_escape(q) + "%"
    return conn.execute(
        "SELECT s.id, u.name AS student, a.title FROM submissions s "
        "JOIN users u ON u.id = s.uid JOIN assignments a ON a.id = s.aid "
        "WHERE a.teacher_id=? AND u.name LIKE ? ESCAPE '\\' ORDER BY s.id",
        (teacher["id"], pattern),
    ).fetchall()


def export_rows(conn, teacher):
    return conn.execute(
        "SELECT u.name, s.score FROM submissions s JOIN users u ON u.id = s.uid "
        "JOIN assignments a ON a.id = s.aid WHERE a.teacher_id=? ORDER BY s.id",
        (teacher["id"],),
    ).fetchall()


def backup_rows(conn, teacher):
    """Mỗi cặp (sinh viên, bài) lấy bài nộp mới nhất đã có điểm."""
    rows = conn.execute(
        "SELECT u.name AS user, s.aid AS aid, s.score AS score FROM submissions s "
        "JOIN users u ON u.id = s.uid JOIN assignments a ON a.id = s.aid "
        "WHERE a.teacher_id=? AND s.score IS NOT NULL ORDER BY s.id",
        (teacher["id"],),
    ).fetchall()
    latest = {}
    for r in rows:
        latest[(r["user"], r["aid"])] = r["score"]
    return [(u, a, s) for (u, a), s in latest.items()]


def import_backup(conn, teacher, items):
    """Nhập điểm: kiểm toàn bộ trước, rồi ghi trong MỘT giao dịch (Lab 7, Bước 2)."""
    resolved = []
    for name, aid, score_text in items:
        a = conn.execute("SELECT max_score FROM assignments WHERE id=? AND teacher_id=?",
                         (aid, teacher["id"])).fetchone()
        if a is None:
            raise ValidationError("bài tập không thuộc lớp của bạn")
        u = conn.execute("SELECT id FROM users WHERE name=? AND role='student'", (name,)).fetchone()
        if u is None:
            raise ValidationError("sinh viên không tồn tại")
        s = conn.execute("SELECT id FROM submissions WHERE aid=? AND uid=? ORDER BY id DESC LIMIT 1",
                         (aid, u["id"])).fetchone()
        if s is None:
            raise ValidationError("sinh viên chưa có bài nộp cho bài tập này")
        resolved.append((s["id"], parse_score(score_text, a["max_score"])))
    with tx(conn):
        for sid, score in resolved:
            conn.execute("UPDATE submissions SET score=?, version=version+1 WHERE id=?",
                         (score, sid))
        audit(conn, teacher["id"], "import", f"n={len(resolved)}")
    return len(resolved)


def get_user(conn, uid):
    row = conn.execute("SELECT id, name, role, active FROM users WHERE id=?", (uid,)).fetchone()
    if row is None:
        raise NotFoundError
    return row
