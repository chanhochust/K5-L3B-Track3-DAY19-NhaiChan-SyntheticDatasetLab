"""Task generator: question (Vietnamese) + reference SQL, drawn from templates by seed.

reset(seed) is deterministic: same seed -> same template, same parameters.
A candidate is accepted only if its reference result is non-trivial on snapshot A and
DIFFERS between snapshot A and B (otherwise a hard-coded answer could not be caught).
"""
from __future__ import annotations

import random
from dataclasses import asdict, dataclass

from library_db import AUTHORS, CITIES, GENRES, ensure_snapshots
from verifier import run_query, same_result


@dataclass
class Task:
    task_id: str
    seed: int
    template: str
    level: int
    question: str
    reference_sql: str
    ordered: bool

    def to_dict(self) -> dict:
        return asdict(self)


def _q(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


# Each template: (name, level, fn(rng) -> (question, sql, ordered))
def t_count_genre(r):
    g = r.choice(GENRES)
    return (f"Thư viện có bao nhiêu đầu sách (số dòng trong bảng books) thuộc thể loại '{g}'?",
            f"SELECT COUNT(*) FROM books WHERE genre = {_q(g)}", False)


def t_titles_genre_year(r):
    g, y = r.choice(GENRES), r.randint(2000, 2018)
    return (f"Liệt kê title của các sách thể loại '{g}' xuất bản từ năm {y} trở về sau. "
            f"Trả về một cột title, sắp xếp theo year tăng dần, cùng năm thì theo title tăng dần.",
            f"SELECT title FROM books WHERE genre = {_q(g)} AND year >= {y} ORDER BY year, title", True)


def t_members_city_joined(r):
    c, y = r.choice(CITIES), r.randint(2017, 2022)
    return (f"Có bao nhiêu bạn đọc ở thành phố '{c}' tham gia thư viện trước năm {y} (join_year < {y})?",
            f"SELECT COUNT(*) FROM members WHERE city = {_q(c)} AND join_year < {y}", False)


def t_books_by_author(r):
    a = r.choice(AUTHORS)[0]
    return (f"Tác giả '{a}' có bao nhiêu đầu sách trong thư viện?",
            f"SELECT COUNT(*) FROM books b JOIN authors a ON a.author_id = b.author_id "
            f"WHERE a.name = {_q(a)}", False)


def t_copies_per_genre(r):
    y = r.randint(1995, 2015)
    return (f"Với các sách xuất bản từ năm {y} trở về sau, mỗi thể loại có tổng bao nhiêu bản (tổng copies)? "
            f"Trả về hai cột: genre, tổng copies.",
            f"SELECT genre, SUM(copies) FROM books WHERE year >= {y} GROUP BY genre", False)


def t_loans_city(r):
    c = r.choice(CITIES)
    return (f"Có tổng cộng bao nhiêu lượt mượn do bạn đọc ở thành phố '{c}' thực hiện?",
            f"SELECT COUNT(*) FROM loans l JOIN members m ON m.member_id = l.member_id "
            f"WHERE m.city = {_q(c)}", False)


def t_loans_month(r):
    y, m = r.choice([2023, 2024]), r.randint(1, 12)
    return (f"Có bao nhiêu lượt mượn có loan_date trong tháng {m} năm {y}?",
            f"SELECT COUNT(*) FROM loans WHERE strftime('%Y-%m', loan_date) = '{y}-{m:02d}'", False)


def t_top_authors(r):
    n = r.randint(22, 32)
    return (f"Liệt kê các tác giả có tổng số lượt mượn sách của họ từ {n} trở lên. "
            f"Trả về hai cột: tên tác giả, số lượt mượn; sắp xếp theo số lượt giảm dần, "
            f"bằng nhau thì theo tên tăng dần.",
            f"SELECT a.name, COUNT(*) AS n FROM loans l JOIN books b ON b.book_id = l.book_id "
            f"JOIN authors a ON a.author_id = b.author_id GROUP BY a.author_id "
            f"HAVING COUNT(*) >= {n} ORDER BY n DESC, a.name", True)


def t_top_genre_city(r):
    c = r.choice(CITIES)
    return (f"Thể loại nào được bạn đọc ở thành phố '{c}' mượn nhiều lượt nhất? "
            f"Trả về hai cột: genre, số lượt mượn. Nếu nhiều thể loại bằng nhau ở vị trí cao nhất, trả về tất cả.",
            f"WITH g AS (SELECT b.genre, COUNT(*) AS n FROM loans l "
            f"JOIN books b ON b.book_id = l.book_id JOIN members m ON m.member_id = l.member_id "
            f"WHERE m.city = {_q(c)} GROUP BY b.genre) "
            f"SELECT genre, n FROM g WHERE n = (SELECT MAX(n) FROM g)", False)


def t_distinct_borrowers(r):
    g = r.choice(GENRES)
    return (f"Có bao nhiêu bạn đọc khác nhau đã mượn ít nhất một sách thể loại '{g}'?",
            f"SELECT COUNT(DISTINCT l.member_id) FROM loans l JOIN books b ON b.book_id = l.book_id "
            f"WHERE b.genre = {_q(g)}", False)


def t_never_borrowed_genre(r):
    c, g = r.choice(CITIES), r.choice(GENRES)
    return (f"Liệt kê name của các bạn đọc ở thành phố '{c}' CHƯA TỪNG mượn sách thể loại '{g}' nào. "
            f"Trả về một cột name.",
            f"SELECT m.name FROM members m WHERE m.city = {_q(c)} AND m.member_id NOT IN ("
            f"SELECT l.member_id FROM loans l JOIN books b ON b.book_id = l.book_id "
            f"WHERE b.genre = {_q(g)})", False)


def t_unreturned_genre(r):
    g = r.choice(GENRES)
    return (f"Có bao nhiêu lượt mượn sách thể loại '{g}' hiện CHƯA được trả (return_date là NULL)?",
            f"SELECT COUNT(*) FROM loans l JOIN books b ON b.book_id = l.book_id "
            f"WHERE b.genre = {_q(g)} AND l.return_date IS NULL", False)


def t_late_returns(r):
    d = r.randint(34, 38)
    return (f"Liệt kê các lượt mượn đã trả và trả sau hơn {d} ngày (số ngày từ loan_date đến return_date > {d}). "
            f"Trả về hai cột: title của sách, name của bạn đọc; sắp xếp theo title rồi name tăng dần.",
            f"SELECT b.title, m.name FROM loans l JOIN books b ON b.book_id = l.book_id "
            f"JOIN members m ON m.member_id = l.member_id WHERE l.return_date IS NOT NULL "
            f"AND julianday(l.return_date) - julianday(l.loan_date) > {d} ORDER BY b.title, m.name", True)


def t_avg_loans_per_member_city(r):
    c = r.choice(CITIES)
    return (f"Tính số lượt mượn trung bình trên mỗi bạn đọc ở thành phố '{c}', tính cả bạn đọc chưa mượn lượt nào "
            f"(tính là 0). Trả về một số, làm tròn 2 chữ số thập phân.",
            f"SELECT ROUND(AVG(cnt), 2) FROM (SELECT m.member_id, COUNT(l.loan_id) AS cnt FROM members m "
            f"LEFT JOIN loans l ON l.member_id = m.member_id WHERE m.city = {_q(c)} GROUP BY m.member_id)",
            False)


TEMPLATES = [
    ("count_genre", 1, t_count_genre),
    ("titles_genre_year", 1, t_titles_genre_year),
    ("members_city_joined", 1, t_members_city_joined),
    ("books_by_author", 2, t_books_by_author),
    ("copies_per_genre", 2, t_copies_per_genre),
    ("loans_city", 2, t_loans_city),
    ("loans_month", 2, t_loans_month),
    ("top_authors", 3, t_top_authors),
    ("top_genre_city", 3, t_top_genre_city),
    ("distinct_borrowers", 3, t_distinct_borrowers),
    ("never_borrowed_genre", 4, t_never_borrowed_genre),
    ("unreturned_genre", 4, t_unreturned_genre),
    ("late_returns", 4, t_late_returns),
    ("avg_loans_per_member_city", 4, t_avg_loans_per_member_city),
]


def _acceptable(rows_a, rows_b, ordered) -> bool:
    if not rows_a or all(v in (None, 0) for row in rows_a for v in row):
        return False
    return not same_result(rows_a, rows_b, ordered)


def reset(seed: int, max_tries: int = 30) -> Task | None:
    """Deterministic task for this seed; None if no acceptable parameters were found."""
    name, level, fn = TEMPLATES[seed % len(TEMPLATES)]
    rng = random.Random(seed)
    paths = ensure_snapshots()
    for _ in range(max_tries):
        question, sql, ordered = fn(rng)
        if _acceptable(run_query(paths["A"], sql), run_query(paths["B"], sql), ordered):
            return Task(f"t{seed:04d}", seed, name, level, question, sql, ordered)
    return None


def make_tasks(seeds) -> tuple[list[Task], list[int]]:
    tasks, skipped = [], []
    for s in seeds:
        t = reset(s)
        (tasks.append(t) if t else skipped.append(s))
    return tasks, skipped


if __name__ == "__main__":
    ts, sk = make_tasks(range(56))
    print(f"{len(ts)} tasks, skipped seeds: {sk}")
    for t in ts[:14]:
        print(t.task_id, f"L{t.level}", t.template, "|", t.question[:90])
