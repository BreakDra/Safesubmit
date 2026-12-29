"""Tải lên an toàn (Lab 6: V07, V13): danh sách trắng, chữ ký tệp, zip an toàn, ghi O_EXCL."""
import contextlib
import io
import os
import re
import uuid
import zipfile
from pathlib import PurePosixPath

from .config import MAX_UPLOAD_BYTES, MAX_ZIP_RATIO, MAX_ZIP_UNPACKED_BYTES
from .validators import ValidationError, filename as check_filename, resolve_inside

ALLOWED_EXT = (".pdf", ".zip", ".txt", ".py")
_WRITE_FLAGS = (
    os.O_WRONLY | os.O_CREAT | os.O_EXCL
    | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
)


def check_zip(data):
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            total = 0
            for info in z.infolist():
                name = info.filename
                if (not name or "\\" in name or "\x00" in name or name.startswith("/")
                        or re.match(r"^[A-Za-z]:", name) or ".." in PurePosixPath(name).parts):
                    raise ValidationError("zip chứa đường dẫn không an toàn")
                total += info.file_size
                if total > MAX_ZIP_UNPACKED_BYTES:
                    raise ValidationError("zip giải nén quá lớn")
                if info.compress_size and info.file_size > MAX_ZIP_RATIO * info.compress_size:
                    raise ValidationError("tỉ lệ nén bất thường (nghi bom giải nén)")
            if z.testzip() is not None:
                raise ValidationError("zip bị hỏng")
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, RuntimeError,
            NotImplementedError, EOFError) as exc:
        raise ValidationError("zip không đọc được") from exc


def check_upload(name, data):
    """Kiểm tên và nội dung trước khi chạm vào CSDL hay hệ tệp; trả đuôi đã chuẩn hóa."""
    fname = check_filename(name)
    ext = os.path.splitext(fname)[1].lower()
    if ext not in ALLOWED_EXT:
        raise ValidationError("loại tệp không được phép (chỉ .pdf .zip .txt .py)")
    if not data:
        raise ValidationError("tệp rỗng")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValidationError("tệp vượt quá 5 MiB")
    if ext == ".pdf":
        if not data.startswith(b"%PDF-"):
            raise ValidationError("nội dung không phải PDF")
    elif ext == ".zip":
        if not data.startswith(b"PK\x03\x04"):
            raise ValidationError("nội dung không phải ZIP")
        check_zip(data)
    else:
        if b"\x00" in data:
            raise ValidationError("tệp văn bản chứa byte NUL")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValidationError("tệp văn bản phải là UTF-8") from exc
    return ext


def save_new_file(upload_dir, ext, data):
    """Tên lưu do máy chủ sinh; O_EXCL nên không bao giờ ghi đè (Lab 6, V07)."""
    stored = uuid.uuid4().hex + ext
    path = resolve_inside(upload_dir, stored)
    fd = os.open(path, _WRITE_FLAGS, 0o600)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(path)
        raise
    return stored, path
