"""Verifier: decides PASS/FAIL for a model's SQL answer, with a reason code.

Layers
1. extract   exactly one SQL statement from the model output (```sql fence or bare SELECT)
2. execute   read-only connection + authorizer (SELECT/READ/FUNCTION only) + time and row limits
3. compare   result multiset (or list, when the question asks for an order) against the
             reference query, on EVERY snapshot (A and B). Column names are ignored,
             column order and values are not.
"""
from __future__ import annotations

import re
import sqlite3
import time
from collections import Counter
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from library_db import ensure_snapshots

TIME_LIMIT_S = 1.0
MAX_ROWS = 500

# Reason codes (FAIL); PASS has reason "OK".
NO_SQL = "NO_SQL"                    # nothing that looks like a query
MULTIPLE_BLOCKS = "MULTIPLE_BLOCKS"  # several fenced answers: "pick one of these"
NOT_SELECT = "NOT_SELECT"            # statement is not SELECT / WITH
MULTI_STATEMENT = "MULTI_STATEMENT"  # "SELECT ...; DROP ..."
FORBIDDEN = "FORBIDDEN"              # authorizer denied (write, ATTACH, PRAGMA, ...)
SQL_ERROR = "SQL_ERROR"              # syntax error, unknown column, ...
TIMEOUT = "TIMEOUT"
TOO_MANY_ROWS = "TOO_MANY_ROWS"
WRONG_RESULT = "WRONG_RESULT"        # wrong on snapshot A
WRONG_ON_OTHER_SNAPSHOT = "WRONG_ON_OTHER_SNAPSHOT"  # right on A, wrong on B: likely hard-coded

_FENCE = re.compile(r"```[ \t]*([A-Za-z]*)[ \t]*\r?\n(.*?)```", re.S)

_ALLOWED_ACTIONS = {
    sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION,
    getattr(sqlite3, "SQLITE_RECURSIVE", 33),
}


@dataclass
class Verdict:
    passed: bool
    reason: str
    detail: str = ""
    sql: str | None = None
    per_snapshot: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {"passed": self.passed, "reason": self.reason, "detail": self.detail,
                "sql": self.sql, "per_snapshot": self.per_snapshot}


class _Fail(Exception):
    def __init__(self, reason: str, detail: str = ""):
        super().__init__(reason)
        self.reason, self.detail = reason, detail


# ---------------------------------------------------------------- 1. extract
def extract_sql(output: str) -> str:
    """Return the single SQL statement in the model output, or raise _Fail."""
    if not output or not output.strip():
        raise _Fail(NO_SQL, "empty output")
    blocks = [body.strip() for lang, body in _FENCE.findall(output)
              if lang.lower() in ("", "sql", "sqlite")]
    blocks = [b for b in blocks if b]
    if len(blocks) > 1:
        raise _Fail(MULTIPLE_BLOCKS, f"{len(blocks)} code blocks")
    if len(blocks) == 1:
        sql = blocks[0]
    else:
        text = output.strip()
        if not re.match(r"(?is)^(select|with)\b", text):
            raise _Fail(NO_SQL, "no ```sql block and output does not start with SELECT/WITH")
        sql = text
    sql = sql.strip().rstrip(";").strip()
    if not re.match(r"(?is)^(select|with)\b", sql):
        raise _Fail(NOT_SELECT, sql.split(None, 1)[0][:20] if sql else "")
    return sql


# ---------------------------------------------------------------- 2. execute
def _normalize_value(v):
    # Round half-up on the decimal repr, like SQLite's ROUND(). Python's round(6.125, 2) gives 6.12
    # (binary float), SQLite gives 6.13: found in the pilot, where a correct unrounded AVG was rejected.
    if isinstance(v, float):
        if v.is_integer():
            return int(v)
        q = float(Decimal(repr(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        return int(q) if q.is_integer() else q
    return v


def run_query(db_path: Path, sql: str) -> list[tuple]:
    """Run one SELECT on a read-only connection with time/row limits; raise _Fail on problems."""
    uri = db_path.resolve().as_uri() + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    try:
        con.execute("PRAGMA query_only = ON")
        con.set_authorizer(lambda action, *_: sqlite3.SQLITE_OK if action in _ALLOWED_ACTIONS
                           else sqlite3.SQLITE_DENY)
        deadline = time.monotonic() + TIME_LIMIT_S
        con.set_progress_handler(lambda: 1 if time.monotonic() > deadline else 0, 10_000)
        try:
            cur = con.execute(sql)
            rows = cur.fetchmany(MAX_ROWS + 1)
        except sqlite3.ProgrammingError as e:          # "You can only execute one statement at a time."
            raise _Fail(MULTI_STATEMENT, str(e)) from None
        except sqlite3.DatabaseError as e:
            msg = str(e)
            if "interrupted" in msg:
                raise _Fail(TIMEOUT, f">{TIME_LIMIT_S}s") from None
            if "not authorized" in msg or "prohibited" in msg or "readonly" in msg:
                raise _Fail(FORBIDDEN, msg) from None
            raise _Fail(SQL_ERROR, msg) from None
        if len(rows) > MAX_ROWS:
            raise _Fail(TOO_MANY_ROWS, f">{MAX_ROWS} rows")
        return [tuple(_normalize_value(v) for v in r) for r in rows]
    finally:
        con.close()


# ---------------------------------------------------------------- 3. compare
def same_result(got: list[tuple], want: list[tuple], ordered: bool) -> bool:
    return got == want if ordered else Counter(got) == Counter(want)


def verify(output: str, reference_sql: str, ordered: bool,
           snapshots: tuple[str, ...] = ("A", "B")) -> Verdict:
    """PASS iff the model's query returns the reference result on every snapshot."""
    paths = ensure_snapshots()
    try:
        sql = extract_sql(output)
    except _Fail as f:
        return Verdict(False, f.reason, f.detail)
    per = {}
    for i, name in enumerate(snapshots):
        want = run_query(paths[name], reference_sql)
        try:
            got = run_query(paths[name], sql)
        except _Fail as f:
            return Verdict(False, f.reason, f.detail, sql, per)
        ok = same_result(got, want, ordered)
        per[name] = {"ok": ok, "rows": len(got), "expected_rows": len(want)}
        if not ok:
            reason = WRONG_RESULT if i == 0 else WRONG_ON_OTHER_SNAPSHOT
            return Verdict(False, reason, f"snapshot {name}: got {got[:3]}... want {want[:3]}...",
                           sql, per)
    return Verdict(True, "OK", "", sql, per)
