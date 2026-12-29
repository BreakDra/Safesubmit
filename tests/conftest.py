"""Adapter cho gói app/ của NHÓM (Lab 2 trở đi). Các file test_*.py là bộ test chung — KHÔNG sửa.

Giữ nguyên các phương thức của lớp Env mà test gọi; cài đặt theo thiết kế của nhóm:
- tạo app bằng create_app() với SS_DB / SS_UPLOAD_DIR / SS_SECRET_KEY trong môi trường;
- CSRF: token lưu trong phiên (khóa "csrf"), form gửi trường csrf_token;
- mật khẩu mẫu trong bảng users được tạo bằng MD5 cũ (dữ liệu di trú, Lab 5).
"""
import hashlib
import io
import os
import secrets
import sqlite3
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE))
PW = "correct horse battery staple"
SECRET = secrets.token_hex(32)


class Env:
    PW = PW

    def __init__(self, app, root, tmp):
        self.app = app
        self.root, self.tmp = root, tmp
        self.db_path = root / "safesubmit.db"
        self.uploads = root / "uploads"

    def client(self):
        return self.app.test_client()

    def get(self, c, url, **kw):
        return c.get(url, **kw)

    def _token(self, c):
        # Lấy (hoặc tạo) token CSRF trong phiên của client, như form trên trình duyệt sẽ có.
        with c.session_transaction() as s:
            if not s.get("csrf"):
                s["csrf"] = secrets.token_urlsafe(32)
            return s["csrf"]

    def post(self, c, url, data=None, csrf=True, files=None, **kw):
        data = dict(data or {})
        if csrf:
            data["csrf_token"] = self._token(c)
        if files:
            for k, (fname, content) in files.items():
                data[k] = (io.BytesIO(content), fname)
        return c.post(url, data=data, **kw)

    def login(self, name, pw=PW):
        c = self.client()
        r = self.post(c, "/login", {"name": name, "pw": pw})
        assert r.status_code in (200, 302, 303), r.status_code
        return c

    def upload(self, c, aid, name, content, comment=""):
        return self.post(c, "/submit/%d" % aid, {"comment": comment}, files={"file": (name, content)})

    def grade(self, c, sid, score, feedback="", version=None):
        data = {"score": score, "feedback": feedback}
        if version is not None:
            data["version"] = str(version)
        return self.post(c, "/grade/%d" % sid, data)

    def db(self, sql, args=(), write=False):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            rows = conn.execute(sql, args).fetchall()
            if write:
                conn.commit()
            return rows
        finally:
            conn.close()

    def make_user(self, name, pw=PW, role="student"):
        # Tạo bằng MD5 như dữ liệu v0 cũ; lần đăng nhập đầu sẽ di trú sang scrypt.
        self.db("INSERT INTO users(name,pw,role) VALUES(?,?,?)",
                (name, hashlib.md5(pw.encode()).hexdigest(), role), write=True)
        return self.db("SELECT id FROM users WHERE name=?", (name,))[0][0]

    def make_legacy_md5_user(self, name, pw):
        return self.make_user(name, pw, "student")

    def make_assignment(self, teacher_id, title="HW1", max_score=100):
        self.db("INSERT INTO assignments(title,max_score,tpl,teacher_id) VALUES(?,?,?,?)",
                (title, max_score, "Xin chào, $name", teacher_id), write=True)
        return self.db("SELECT MAX(id) FROM assignments")[0][0]

    def make_submission_raw(self, uid, aid, name="x.txt"):
        self.db("INSERT INTO submissions(aid,uid,filename,comment) VALUES(?,?,?,?)",
                (aid, uid, name, ""), write=True)
        return self.db("SELECT MAX(id) FROM submissions")[0][0]

    def score_of(self, sid):
        s = self.db("SELECT score FROM submissions WHERE id=?", (sid,))[0][0]
        return None if s is None else float(s)

    def version_of(self, sid):
        return self.db("SELECT version FROM submissions WHERE id=?", (sid,))[0][0]

    def pw_hash_of(self, name):
        return self.db("SELECT pw FROM users WHERE name=?", (name,))[0][0]

    def default_config_app(self):
        return self.app

    def start_without_secret(self):
        from app import create_app
        old = os.environ.pop("SS_SECRET_KEY", None)
        try:
            create_app()                      # phải ném lỗi: thiếu SS_SECRET_KEY
        finally:
            if old is not None:
                os.environ["SS_SECRET_KEY"] = old


@pytest.fixture
def env(tmp_path, monkeypatch):
    root = tmp_path / "work"
    root.mkdir()
    monkeypatch.chdir(root)
    monkeypatch.setenv("SS_DB", str(root / "safesubmit.db"))
    monkeypatch.setenv("SS_UPLOAD_DIR", str(root / "uploads"))
    monkeypatch.setenv("SS_SECRET_KEY", SECRET)
    from app import create_app
    app = create_app({"TESTING": True})
    yield Env(app, root, tmp_path)


@pytest.fixture
def world(env):
    w = SimpleNamespace(env=env)
    w.admin = env.make_user("admin1", PW, "admin")
    w.t1 = env.make_user("teach1", PW, "teacher")
    w.t2 = env.make_user("teach2", PW, "teacher")
    w.s1 = env.make_user("stud1", PW, "student")
    w.s2 = env.make_user("stud2", PW, "student")
    w.aid = env.make_assignment(w.t1, "HW1", 100)
    for who, uid, attr in (("stud1", w.s1, "own"), ("stud2", w.s2, "other")):
        r = env.upload(env.login(who), w.aid, who + ".txt", ("hello from " + who).encode(), "comment of " + who)
        assert r.status_code == 200, r.get_data(as_text=True)
        setattr(w, attr, env.db("SELECT id FROM submissions WHERE uid=?", (uid,))[0][0])
    return w
