"""Fuzz đột biến cho validators (Lab 8, Bước 3): 100 000 mẫu, chỉ ValueError được phép thoát ra.

Chạy:  python fuzz/fuzz_validators.py [số_mẫu]
Thoát 0 nếu không có lỗi ngoài ValueError; thoát 1 nếu có (kèm mẫu gây lỗi).
"""
import random
import sys
from pathlib import Path

TREE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TREE))

from app import validators as v  # noqa: E402

SEEDS = [
    "alice", "100", "99.5", "../../etc/passwd", "=1+1", "${user.name}", "\u0000", "é",
    "%00", "' OR 1=1--", "Nguyen.Van-A_01", "correct horse battery staple", "1e999", "NaN",
]
ALPHABET = list("abcXYZ019.-_/\\'\"<>&%$={}[]()\x00\n\t ") + ["\u0301", "５", "\u202e", "é", "\ud7ff"]
CHECKS = [
    v.username,
    v.title,
    v.text_block,
    v.password,
    v.filename,
    lambda s: v.parse_score(s, 100),
    lambda s: v.parse_int(s, 1, 100),
    lambda s: v.render_notice(s, "an"),
    lambda s: v.log_safe(s),
]


def mutate(rng, s):
    for _ in range(rng.randint(0, 4)):
        pos = rng.randint(0, len(s))
        s = s[:pos] + rng.choice(ALPHABET) + s[pos:]
    return s


def run(n=100_000, seed=1234):
    rng = random.Random(seed)  # noqa: S311 — fuzz không cần CSPRNG
    failures = []
    for _ in range(n):
        s = mutate(rng, rng.choice(SEEDS))
        for fn in CHECKS:
            try:
                fn(s)
            except ValueError:
                pass
            except Exception as exc:  # noqa: BLE001 — đây chính là thứ cần bắt
                failures.append((repr(s), getattr(fn, "__name__", "lambda"), repr(exc)))
                break
    print(f"fuzz: {n} mẫu, {len(CHECKS)} hàm, lỗi ngoài ValueError: {len(failures)}")
    for item in failures[:10]:
        print("  FAIL", item)
    return 1 if failures else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    sys.exit(run(count))
