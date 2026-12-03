"""Build deterministic SQLite snapshots of a small (fictional) library database.

Snapshot A and B share the schema and the fixed vocab (authors, genres, cities),
but books, members and loans are generated from different seeds. The verifier
runs every query on both, so an answer that hard-codes snapshot A's result fails on B.
"""
from __future__ import annotations

import datetime as dt
import random
import sqlite3
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
SNAPSHOT_SEEDS = {"A": 101, "B": 202}

SCHEMA = """\
CREATE TABLE authors (
  author_id INTEGER PRIMARY KEY,
  name      TEXT NOT NULL,
  country   TEXT NOT NULL
);
CREATE TABLE books (
  book_id   INTEGER PRIMARY KEY,
  title     TEXT NOT NULL,
  author_id INTEGER NOT NULL REFERENCES authors(author_id),
  genre     TEXT NOT NULL,
  year      INTEGER NOT NULL,   -- năm xuất bản
  copies    INTEGER NOT NULL    -- số bản thư viện có
);
CREATE TABLE members (
  member_id INTEGER PRIMARY KEY,
  name      TEXT NOT NULL,
  city      TEXT NOT NULL,
  join_year INTEGER NOT NULL
);
CREATE TABLE loans (
  loan_id     INTEGER PRIMARY KEY,
  book_id     INTEGER NOT NULL REFERENCES books(book_id),
  member_id   INTEGER NOT NULL REFERENCES members(member_id),
  loan_date   TEXT NOT NULL,    -- 'YYYY-MM-DD'
  return_date TEXT              -- 'YYYY-MM-DD', NULL nếu chưa trả
);
"""

# Fixed vocab: identical in every snapshot so task parameters are valid on both.
AUTHORS = [
    ("Trần Minh Khang", "Việt Nam"), ("Lê Thu Hà", "Việt Nam"), ("Phạm Quốc Bảo", "Việt Nam"),
    ("Nguyễn Hoài An", "Việt Nam"), ("Đỗ Thanh Tâm", "Việt Nam"), ("Võ Ngọc Lan", "Việt Nam"),
    ("Anna Berg", "Thụy Điển"), ("Kenji Mori", "Nhật Bản"), ("Lucas Moreau", "Pháp"),
    ("Sofia Ricci", "Ý"), ("Daniel Hart", "Anh"), ("Mei Lin", "Trung Quốc"),
]
GENRES = ["Tiểu thuyết", "Khoa học", "Lịch sử", "Thiếu nhi", "Kinh tế", "Thơ"]
CITIES = ["Hà Nội", "Hải Phòng", "Đà Nẵng", "Huế", "Cần Thơ", "TP.HCM"]

_NOUNS = ["Mùa hè", "Dòng sông", "Ngọn đồi", "Thành phố", "Con đường", "Ký ức", "Bầu trời",
          "Hòn đảo", "Khu vườn", "Ngôi sao", "Cánh đồng", "Bến cảng", "Chiếc lá", "Giấc mơ"]
_ADJS = ["xanh", "cuối cùng", "im lặng", "rực rỡ", "xa xôi", "bí ẩn", "mùa đông", "tuổi thơ",
         "không tên", "phía trước", "đầu tiên", "của gió"]
_SURNAMES = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan", "Vũ", "Đặng", "Bùi"]
_MIDDLE = ["Văn", "Thị", "Minh", "Thu", "Đức", "Ngọc", "Quang", "Thanh"]
_GIVEN = ["An", "Bình", "Chi", "Dũng", "Giang", "Hải", "Hương", "Khoa", "Linh", "Mai",
          "Nam", "Oanh", "Phúc", "Quân", "Sơn", "Trang", "Tuấn", "Vy", "Yến", "Long"]

N_BOOKS, N_MEMBERS, N_LOANS = 60, 40, 300
_START, _END = dt.date(2023, 1, 1), dt.date(2024, 12, 31)


def _unique(rng: random.Random, make, n: int) -> list[str]:
    seen: list[str] = []
    while len(seen) < n:
        s = make(rng)
        if s not in seen:
            seen.append(s)
    return seen


def build_snapshot(path: Path, seed: int) -> None:
    rng = random.Random(seed)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    con.executescript(SCHEMA)
    con.executemany("INSERT INTO authors VALUES (?,?,?)",
                    [(i + 1, n, c) for i, (n, c) in enumerate(AUTHORS)])

    titles = _unique(rng, lambda r: f"{r.choice(_NOUNS)} {r.choice(_ADJS)}", N_BOOKS)
    books = [(i + 1, t, rng.randint(1, len(AUTHORS)), rng.choice(GENRES),
              rng.randint(1990, 2024), rng.randint(1, 5)) for i, t in enumerate(titles)]
    con.executemany("INSERT INTO books VALUES (?,?,?,?,?,?)", books)

    names = _unique(rng, lambda r: f"{r.choice(_SURNAMES)} {r.choice(_MIDDLE)} {r.choice(_GIVEN)}",
                    N_MEMBERS)
    members = [(i + 1, n, rng.choice(CITIES), rng.randint(2015, 2024)) for i, n in enumerate(names)]
    con.executemany("INSERT INTO members VALUES (?,?,?,?)", members)

    span = (_END - _START).days
    loans = []
    for i in range(N_LOANS):
        d0 = _START + dt.timedelta(days=rng.randint(0, span))
        ret = None if rng.random() < 0.2 else (d0 + dt.timedelta(days=rng.randint(1, 40))).isoformat()
        loans.append((i + 1, rng.randint(1, N_BOOKS), rng.randint(1, N_MEMBERS), d0.isoformat(), ret))
    con.executemany("INSERT INTO loans VALUES (?,?,?,?,?)", loans)
    con.commit()
    con.close()


def snapshot_path(name: str) -> Path:
    return DATA_DIR / f"library_{name}.db"


def ensure_snapshots(force: bool = False) -> dict[str, Path]:
    paths = {}
    for name, seed in SNAPSHOT_SEEDS.items():
        p = snapshot_path(name)
        if force or not p.exists():
            build_snapshot(p, seed)
        paths[name] = p
    return paths


if __name__ == "__main__":
    for name, p in ensure_snapshots(force=True).items():
        con = sqlite3.connect(p)
        counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
                  for t in ("authors", "books", "members", "loans")}
        print(name, p, counts)
