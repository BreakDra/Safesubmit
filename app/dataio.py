"""Xuất CSV, sao lưu JSON có lược đồ (Lab 7: V08, V14)."""
import csv
import io
import json

from .config import MAX_BACKUP_BYTES, MAX_BACKUP_ITEMS
from .validators import ValidationError, username

_FORMULA_PREFIX = ("=", "+", "-", "@", "\t", "\r", "\n")


def csv_cell(value):
    """Vô hiệu công thức CSV: ô bắt đầu bằng = + - @ TAB CR LF được thêm dấu nháy (Lab 7, V14)."""
    text = "" if value is None else str(value)
    if text.startswith(_FORMULA_PREFIX):
        text = "'" + text
    return text


def export_csv(rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["name", "score"])
    for name, score in rows:
        writer.writerow([csv_cell(name), csv_cell(score)])
    return buf.getvalue()


def dump_backup(rows):
    """rows: (tên, mã bài, điểm float). Điểm xuất dạng chuỗi hai chữ số thập phân."""
    items = [{"user": u, "assignment": int(a), "score": "%.2f" % s} for u, a, s in rows]
    return json.dumps(items, ensure_ascii=False).encode("utf-8")


def parse_backup(data):
    """Trả danh sách (tên, mã bài, điểm chuỗi). Lược đồ chặt: đúng 3 khóa, đúng kiểu (Lab 7)."""
    if len(data) > MAX_BACKUP_BYTES:
        raise ValidationError("tệp sao lưu quá lớn")
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValidationError("sao lưu không phải UTF-8") from exc
    try:
        items = json.loads(text)
    except (ValueError, RecursionError) as exc:
        raise ValidationError("JSON không hợp lệ") from exc
    if not isinstance(items, list) or len(items) > MAX_BACKUP_ITEMS:
        raise ValidationError("sao lưu phải là danh sách không quá 5000 mục")
    out = []
    for item in items:
        if not isinstance(item, dict) or set(item) != {"user", "assignment", "score"}:
            raise ValidationError("mục sao lưu sai lược đồ")
        user = username(item["user"])
        aid = item["assignment"]
        if type(aid) is not int or aid < 1:          # loại trừ bool
            raise ValidationError("mã bài tập không hợp lệ")
        score = item["score"]
        if not isinstance(score, str):
            raise ValidationError("điểm sao lưu phải là chuỗi")
        out.append((user, aid, score))
    return out
