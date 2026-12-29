"""Kiểm tra đầu vào bằng danh sách trắng (Lab 3: V16, V04; Lab 7: V09).

Quy tắc: chuẩn hóa NFC rồi mới kiểm; dùng re.fullmatch; mọi lỗi đều là ValidationError (ValueError).
"""
import re
import string
import unicodedata
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path


class ValidationError(ValueError):
    """Đầu vào không hợp lệ. Là ValueError để bộ fuzz/hypothesis bắt đúng một loại lỗi."""


_USERNAME = re.compile(r"[A-Za-z0-9._-]{3,64}")
_SCORE = re.compile(r"[0-9]{1,6}(?:\.[0-9]{1,4})?", re.ASCII)
_INT = re.compile(r"[0-9]{1,9}", re.ASCII)
_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")       # cho phép TAB, LF, CR
_LOG_UNSAFE = re.compile(r"[\x00-\x1f\x7f\x85\u2028\u2029]")
_FILENAME_BAD = re.compile(r"[\x00-\x1f\x7f/\\]")
COMMON_PASSWORDS = frozenset({
    "password", "password1", "password1234", "123456789012", "qwertyuiop12",
    "iloveyou1234", "admin12345678", "letmein12345", "welcome12345", "123456123456",
})


def _nfc(value, field):
    if not isinstance(value, str):
        raise ValidationError(f"{field}: kiểu dữ liệu không hợp lệ")
    return unicodedata.normalize("NFC", value)


def username(value):
    v = _nfc(value, "tên đăng nhập")
    if not _USERNAME.fullmatch(v):
        raise ValidationError("tên đăng nhập chỉ gồm chữ, số, . _ - (3–64 ký tự)")
    return v


def title(value, max_len=120):
    v = _nfc(value, "tiêu đề").strip()
    if not 1 <= len(v) <= max_len or _CONTROL.search(v):
        raise ValidationError("tiêu đề không hợp lệ")
    return v


def text_block(value, max_len=2000):
    v = _nfc(value, "nội dung")
    if len(v) > max_len or _CONTROL.search(v):
        raise ValidationError("nội dung quá dài hoặc chứa ký tự điều khiển")
    return v


def password(value):
    v = _nfc(value, "mật khẩu")
    if not 12 <= len(v) <= 128:
        raise ValidationError("mật khẩu cần 12–128 ký tự")
    if v.lower() in COMMON_PASSWORDS:
        raise ValidationError("mật khẩu quá phổ biến")
    return v


def filename(value):
    v = _nfc(value, "tên tệp").strip()
    if not 1 <= len(v) <= 120 or _FILENAME_BAD.search(v) or v in (".", ".."):
        raise ValidationError("tên tệp không hợp lệ")
    return v


def parse_int(value, lo, hi):
    if not isinstance(value, str) or not _INT.fullmatch(value.strip()):
        raise ValidationError("số nguyên không hợp lệ")
    n = int(value.strip())
    if not lo <= n <= hi:
        raise ValidationError("số nằm ngoài khoảng cho phép")
    return n


def parse_score(value, max_score):
    """Điểm: chuỗi ASCII dạng 123.45, làm tròn 0,01, nằm trong [0, max_score] (Lab 7, V09)."""
    if not isinstance(value, str):
        raise ValidationError("điểm: kiểu dữ liệu không hợp lệ")
    s = value.strip()
    if not _SCORE.fullmatch(s):
        raise ValidationError("điểm phải là số thập phân dương hữu hạn")
    try:
        d = Decimal(s).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError) as exc:
        raise ValidationError("điểm không đọc được") from exc
    if d < 0 or d > Decimal(max_score):
        raise ValidationError("điểm nằm ngoài [0, điểm tối đa]")
    return float(d)


def log_safe(value, limit=200):
    """Làm sạch chuỗi trước khi ghi nhật ký: bỏ ký tự xuống dòng/điều khiển, cắt độ dài (Lab 3)."""
    return _LOG_UNSAFE.sub(" ", str(value))[:limit]


def like_escape(value):
    """Escape cho LIKE ... ESCAPE '\\' để % và _ là ký tự thường (Lab 4, V01)."""
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def resolve_inside(base, name):
    """Trả đường dẫn tuyệt đối của name nằm trong base; ném lỗi nếu thoát ra ngoài (Lab 3, V04)."""
    if not isinstance(name, str) or not name or "\x00" in name or "/" in name or "\\" in name:
        raise ValidationError("tên tệp không hợp lệ")
    base_p = Path(base).resolve()
    target = (base_p / name).resolve()
    if target == base_p or not target.is_relative_to(base_p):
        raise ValidationError("đường dẫn nằm ngoài thư mục cho phép")
    return target


def render_notice(template, name):
    """Thay $name bằng tên người dùng; KHÔNG dùng str.format nên {…} chỉ là văn bản (Lab 3, V16)."""
    tpl = text_block(template, 500)
    return string.Template(tpl).safe_substitute(name=name)
