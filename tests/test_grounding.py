"""The grounding check must not treat an incomplete table scan as evidence of absence."""
import sqlite3
import unittest

from vtqa.db import all_cells
from vtqa.verify import decide


class GroundingTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)

    def test_answer_beyond_cap_keeps_confidence(self):
        self.db.execute("CREATE TABLE places (city)")
        self.db.executemany("INSERT INTO places VALUES (?)", [("Paris",), ("Seoul",), ("Lima",)])
        cells = all_cells(self.db, max_cells=2)
        votes = [{"ok": True, "answer": ["lima"]}] * 3
        verdict = decide("Which city?", votes, cells, 3)
        self.assertEqual((verdict.flags, verdict.confidence), ([], 1.0))
        count = decide("How many cities?", votes, cells, 3)
        self.assertEqual((count.flags, count.confidence), (["type_mismatch"], 0.5))

    def test_exact_cap_is_still_complete(self):
        self.db.execute("CREATE TABLE places (city)")
        self.db.executemany("INSERT INTO places VALUES (?)", [("Paris",), ("Seoul",), (None,)])
        cells = all_cells(self.db, max_cells=2)
        self.assertEqual(cells, ["paris", "seoul"])
        verdict = decide("Which city?", [{"ok": True, "answer": ["lima"]}], cells, 1)
        self.assertEqual((verdict.flags, verdict.confidence), (["ungrounded"], 0.5))

    def test_cap_in_the_middle_of_a_wide_row(self):
        self.db.execute("CREATE TABLE places (first, second, third)")
        self.db.execute("INSERT INTO places VALUES ('Paris', 'Seoul', 'Lima')")
        self.assertIsNone(all_cells(self.db, max_cells=2))

    def test_cap_across_tables(self):
        for table in ("a", "b", "c"):
            self.db.execute(f"CREATE TABLE {table} (city)")
            self.db.execute(f"INSERT INTO {table} VALUES (?)", (table,))
        self.assertIsNone(all_cells(self.db, max_cells=2))
