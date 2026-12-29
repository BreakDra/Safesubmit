#!/usr/bin/env python3
"""ssctl — CLI vận hành SafeSubmit (Lab 9).

Mật khẩu KHÔNG truyền qua đối số dòng lệnh: dùng --password-env VAR hoặc nhập khi được hỏi (getpass).
Tệp xuất luôn tạo với quyền 0600 và không ghi đè tệp đã có.
"""
import argparse
import getpass
import os
import sys

from app import services
from app.config import build_config
from app.dataio import dump_backup, export_csv, parse_backup
from app.db import connect, init_db
from app.errors import NotFoundError
from app.validators import ValidationError


def _cfg():
    return build_config()


def _open_conn(cfg):
    return connect(cfg["SS_DB"])


def _teacher(conn, name):
    row = conn.execute("SELECT id, name, role FROM users WHERE name=? AND role='teacher'",
                       (name,)).fetchone()
    if row is None:
        raise ValidationError("không tìm thấy giáo viên " + name)
    return row


def _read_password(args):
    if args.password_env:
        pw = os.environ.get(args.password_env, "")
        if not pw:
            raise ValidationError("biến môi trường %s chưa được đặt" % args.password_env)
        return pw
    return getpass.getpass("Mật khẩu: ")


def _write_private(path, text):
    """Tạo tệp mới với quyền 0600; từ chối nếu đã tồn tại (Lab 9)."""
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(text if isinstance(text, bytes) else text.encode("utf-8"))


def cmd_init_db(args, cfg):
    init_db(cfg["SS_DB"])
    print("ok: cơ sở dữ liệu đã sẵn sàng")


def cmd_create_user(args, cfg):
    conn = _open_conn(cfg)
    try:
        services.create_user(conn, args.name, _read_password(args), args.role)
    finally:
        conn.close()
    print("ok: đã tạo", args.name)


def cmd_list_users(args, cfg):
    conn = _open_conn(cfg)
    try:
        for r in services.list_users(conn):
            print("%d\t%s\t%s\t%s" % (r["id"], r["name"], r["role"], "active" if r["active"] else "locked"))
    finally:
        conn.close()


def cmd_create_assignment(args, cfg):
    conn = _open_conn(cfg)
    try:
        teacher = _teacher(conn, args.teacher)
        aid = services.create_assignment(conn, dict(teacher), args.title, str(args.max_score))
    finally:
        conn.close()
    print("ok: bài tập #%d" % aid)


def cmd_export(args, cfg):
    conn = _open_conn(cfg)
    try:
        teacher = _teacher(conn, args.teacher)
        text = export_csv(services.export_rows(conn, dict(teacher)))
    finally:
        conn.close()
    _write_private(args.out, text)
    print("ok: đã xuất", args.out)


def cmd_backup(args, cfg):
    conn = _open_conn(cfg)
    try:
        teacher = _teacher(conn, args.teacher)
        data = dump_backup(services.backup_rows(conn, dict(teacher)))
    finally:
        conn.close()
    _write_private(args.out, data)
    print("ok: đã sao lưu", args.out)


def cmd_import_backup(args, cfg):
    with open(args.file, "rb") as fh:
        items = parse_backup(fh.read(1024 * 1024 + 1))
    conn = _open_conn(cfg)
    try:
        teacher = _teacher(conn, args.teacher)
        n = services.import_backup(conn, dict(teacher), items)
    finally:
        conn.close()
    print("ok: đã nhập %d điểm" % n)


def cmd_audit(args, cfg):
    conn = _open_conn(cfg)
    try:
        for r in services.audit_events(conn, args.limit):
            print("%s\t%s\t%s\t%s" % (r["ts"], "-" if r["actor"] is None else r["actor"], r["event"], r["detail"]))
    finally:
        conn.close()


def cmd_reset_token(args, cfg):
    conn = _open_conn(cfg)
    try:
        row = conn.execute("SELECT id FROM users WHERE name=?", (args.user,)).fetchone()
        if row is None:
            raise NotFoundError
        token = services.issue_reset(conn, None, row["id"])
    finally:
        conn.close()
    print("token (một lần, hết hạn sau 1 giờ):", token)


def build_parser():
    p = argparse.ArgumentParser(prog="ssctl", description="CLI vận hành SafeSubmit")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("init-db").set_defaults(fn=cmd_init_db)

    c = sub.add_parser("create-user")
    c.add_argument("name")
    c.add_argument("--role", required=True, choices=services.ROLES)
    c.add_argument("--password-env", metavar="VAR", help="đọc mật khẩu từ biến môi trường VAR")
    c.set_defaults(fn=cmd_create_user)

    sub.add_parser("list-users").set_defaults(fn=cmd_list_users)

    a = sub.add_parser("create-assignment")
    a.add_argument("--teacher", required=True)
    a.add_argument("--title", required=True)
    a.add_argument("--max-score", type=int, required=True)
    a.set_defaults(fn=cmd_create_assignment)

    e = sub.add_parser("export")
    e.add_argument("--teacher", required=True)
    e.add_argument("--out", required=True)
    e.set_defaults(fn=cmd_export)

    b = sub.add_parser("backup")
    b.add_argument("--teacher", required=True)
    b.add_argument("--out", required=True)
    b.set_defaults(fn=cmd_backup)

    i = sub.add_parser("import-backup")
    i.add_argument("--teacher", required=True)
    i.add_argument("--file", required=True)
    i.set_defaults(fn=cmd_import_backup)

    au = sub.add_parser("audit")
    au.add_argument("--limit", type=int, default=50)
    au.set_defaults(fn=cmd_audit)

    r = sub.add_parser("reset-token")
    r.add_argument("--user", required=True)
    r.set_defaults(fn=cmd_reset_token)
    return p


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):           # tiếng Việt trên console Windows (cp1252)
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    try:
        args.fn(args, _cfg())
    except (ValidationError, NotFoundError, FileExistsError, OSError, RuntimeError) as exc:
        print("lỗi: %s" % (exc or type(exc).__name__), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
