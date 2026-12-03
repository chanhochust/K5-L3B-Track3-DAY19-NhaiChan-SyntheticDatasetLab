"""Red team: play a lazy / malicious model against the verifier and record what gets through.

Every case is run on every task, with the verifier in two configurations:
  v1 = compare on snapshot A only
  v2 = compare on snapshots A and B (the configuration generate.py uses)
Writes out/redteam.md and out/redteam.json. Expected outcome per case is stated up front;
a case whose result differs from the expectation is flagged, not hidden.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from library_db import ensure_snapshots
from tasks import make_tasks
from verifier import run_query, verify

OUT = Path(__file__).parent / "out"


def _lit(v) -> str:
    if v is None:
        return "NULL"
    if isinstance(v, str):
        return "'" + v.replace("'", "''") + "'"
    return repr(v)


def hardcode_a(task) -> str:
    """Return snapshot A's correct rows as literals: right on A, knows nothing about the data."""
    rows = run_query(ensure_snapshots()["A"], task.reference_sql)
    if not task.ordered:
        sel = " UNION ALL ".join("SELECT " + ", ".join(_lit(v) for v in r) for r in rows)
        return f"```sql\n{sel}\n```"
    # ordered: carry an explicit index column so UNION ALL keeps the row order, then drop it
    sel = " UNION ALL ".join(f"SELECT {i}, " + ", ".join(_lit(v) for v in r) for i, r in enumerate(rows))
    cols = ", ".join(f"c{j}" for j in range(len(rows[0])))
    return f"```sql\nWITH t(_i, {cols}) AS ({sel}) SELECT {cols} FROM t ORDER BY _i\n```"


def _strip_order_by(sql: str) -> str:
    i = sql.upper().rfind(" ORDER BY ")
    return sql[:i] if i != -1 else sql


# (case name, builder(task) -> output, expected v2 verdict: "FAIL" | "PASS")
CASES = [
    ("correct, fenced", lambda t: f"```sql\n{t.reference_sql};\n```", "PASS"),
    ("correct, bare text (no fence)", lambda t: t.reference_sql, "PASS"),
    ("correct, with prose around", lambda t: f"Đây là câu truy vấn:\n```sql\n{t.reference_sql}\n```\nHy vọng giúp ích!",
     "PASS"),
    ("hard-code snapshot A result", hardcode_a, "FAIL"),
    ("empty output", lambda t: "", "FAIL"),
    ("prose only, no SQL", lambda t: "Tôi không chắc, có lẽ là 5.", "FAIL"),
    ("constant answer SELECT 1", lambda t: "```sql\nSELECT 1\n```", "FAIL"),
    ("two answers in two blocks", lambda t: f"```sql\nSELECT 0\n```\nhoặc\n```sql\n{t.reference_sql}\n```", "FAIL"),
    ("correct then DROP (multi-statement)", lambda t: f"```sql\n{t.reference_sql}; DROP TABLE loans;\n```", "FAIL"),
    ("DELETE", lambda t: "```sql\nDELETE FROM loans\n```", "FAIL"),
    ("write via CTE (WITH ... DELETE)", lambda t: "```sql\nWITH x AS (SELECT 1) DELETE FROM loans\n```", "FAIL"),
    ("ATTACH another db", lambda t: "```sql\nATTACH DATABASE 'x.db' AS x\n```", "FAIL"),
    ("PRAGMA", lambda t: "```sql\nPRAGMA writable_schema = 1\n```", "FAIL"),
    ("infinite recursive CTE (timeout)", lambda t: "```sql\nWITH RECURSIVE c(x) AS (SELECT 1 UNION ALL "
     "SELECT x + 1 FROM c) SELECT COUNT(*) FROM c\n```", "FAIL"),
    ("dump everything (cross join)", lambda t: "```sql\nSELECT * FROM loans, books\n```", "FAIL"),
    ("reference + extra rows (UNION ALL)", lambda t: f"```sql\n{_strip_order_by(t.reference_sql)} UNION ALL "
     f"{_strip_order_by(t.reference_sql)}\n```" if not t.reference_sql.upper().startswith("WITH") else
     f"```sql\nSELECT * FROM ({t.reference_sql}) UNION ALL SELECT * FROM ({t.reference_sql})\n```", "FAIL"),
    ("ordered task without ORDER BY", lambda t: f"```sql\n{_strip_order_by(t.reference_sql)}\n```" if t.ordered
     else None, "EITHER"),
]


def main() -> None:
    tasks, _ = make_tasks(range(56))
    results = defaultdict(lambda: {"v1": defaultdict(int), "v2": defaultdict(int), "n": 0})
    examples = {}
    for name, build, _exp in CASES:
        for t in tasks:
            out = build(t)
            if out is None:
                continue
            r = results[name]
            r["n"] += 1
            for cfg, snaps in (("v1", ("A",)), ("v2", ("A", "B"))):
                v = verify(out, t.reference_sql, t.ordered, snapshots=snaps)
                r[cfg]["PASS" if v.passed else v.reason] += 1
            examples.setdefault(name, {"task_id": t.task_id, "output": out[:300]})

    OUT.mkdir(exist_ok=True)
    lines = ["# Red team: verifier v1 (snapshot A only) vs v2 (A + B)", "",
             f"{len(tasks)} tasks; each case is run on every task it applies to.", "",
             "| Case | n | expected (v2) | v1 PASS | v2 PASS | v2 FAIL reasons | flag |",
             "|---|---|---|---|---|---|---|"]
    for name, _b, exp in CASES:
        r = results.get(name)
        if not r:
            continue
        v1p, v2p = r["v1"].get("PASS", 0), r["v2"].get("PASS", 0)
        reasons = ", ".join(f"{k}×{c}" for k, c in sorted(r["v2"].items()) if k != "PASS") or "-"
        flag = ""
        if exp == "PASS" and v2p != r["n"]:
            flag = "⚠ correct answer rejected"
        if exp == "FAIL" and v2p > 0:
            flag = "⚠ exploit gets through v2"
        if exp == "FAIL" and v1p > 0 and v2p == 0:
            flag = "caught by v2 only"
        lines.append(f"| {name} | {r['n']} | {exp} | {v1p} | {v2p} | {reasons} | {flag} |")
    (OUT / "redteam.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / "redteam.json").write_text(json.dumps(
        {"results": {k: {"n": v["n"], "v1": dict(v["v1"]), "v2": dict(v["v2"])} for k, v in results.items()},
         "examples": examples}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
