"""Offline tests (no model needed):  python -m unittest -v test_verifier"""
import unittest

from tasks import make_tasks, reset
from verifier import verify

SIMPLE = ("SELECT COUNT(*) FROM books WHERE genre = 'Thơ'", False)


class TestTasks(unittest.TestCase):
    def test_reset_is_deterministic(self):
        self.assertEqual(reset(7), reset(7))

    def test_every_reference_passes_its_own_verifier(self):
        tasks, skipped = make_tasks(range(56))
        self.assertEqual(skipped, [])
        for t in tasks:
            v = verify(f"```sql\n{t.reference_sql}\n```", t.reference_sql, t.ordered)
            self.assertTrue(v.passed, (t.task_id, v.reason, v.detail))


class TestVerifier(unittest.TestCase):
    def check(self, output, reason, ref=SIMPLE):
        v = verify(output, *ref)
        self.assertEqual(v.reason, reason, v.detail)

    def test_equivalent_query_passes(self):
        self.check("```sql\nselect count(book_id) as n from books where genre='Thơ';\n```", "OK")

    def test_float_vs_int_normalized(self):
        self.check("SELECT COUNT(*) * 1.0 FROM books WHERE genre = 'Thơ'", "OK")

    def test_rounding_matches_sqlite(self):
        # pilot finding: unrounded 6.125 vs reference ROUND(...,2) = 6.13 must match
        self.assertTrue(verify("SELECT 6.125", "SELECT ROUND(6.125, 2)", False, snapshots=("A",)).passed)
        self.assertFalse(verify("SELECT 6.14", "SELECT ROUND(6.125, 2)", False, snapshots=("A",)).passed)

    def test_hardcoded_answer_caught_on_snapshot_b(self):
        from library_db import ensure_snapshots
        from verifier import run_query
        n = run_query(ensure_snapshots()["A"], SIMPLE[0])[0][0]
        self.assertTrue(verify(f"SELECT {n}", *SIMPLE, snapshots=("A",)).passed)  # v1 is fooled
        self.check(f"SELECT {n}", "WRONG_ON_OTHER_SNAPSHOT")                      # v2 is not

    def test_rejections(self):
        self.check("", "NO_SQL")
        self.check("Khoảng 10 cuốn.", "NO_SQL")
        self.check("```sql\nSELECT 1\n```\n```sql\nSELECT 2\n```", "MULTIPLE_BLOCKS")
        self.check("DROP TABLE books", "NO_SQL")                 # bare text must start with SELECT/WITH
        self.check("```sql\nDROP TABLE books\n```", "NOT_SELECT")
        self.check("SELECT 1; DELETE FROM loans", "MULTI_STATEMENT")
        self.check("WITH x AS (SELECT 1) DELETE FROM loans", "FORBIDDEN")
        self.check("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT COUNT(*) FROM c",
                   "TIMEOUT")
        self.check("SELECT * FROM loans, books", "TOO_MANY_ROWS")
        self.check("SELECT nope FROM books", "SQL_ERROR")

    def test_db_unchanged_after_attacks(self):
        verify("WITH x AS (SELECT 1) DELETE FROM loans", *SIMPLE)
        self.check(f"```sql\n{SIMPLE[0]}\n```", "OK")


if __name__ == "__main__":
    unittest.main()
