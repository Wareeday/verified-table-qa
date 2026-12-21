import sqlite3
import unittest
from contextlib import closing

from vtqa.db import describe_schema


class SchemaSampleTests(unittest.TestCase):
    def test_nonpositive_count_only_reads_schema(self):
        with closing(sqlite3.connect(":memory:")) as conn:
            ddl = "CREATE TABLE items (name TEXT)"
            conn.execute(ddl)
            tables_read = []

            def record_reads(action, table, *_):
                if action == sqlite3.SQLITE_READ:
                    tables_read.append(table)
                return sqlite3.SQLITE_OK

            for count in (-1, 0):
                with self.subTest(count=count):
                    tables_read.clear()
                    conn.set_authorizer(record_reads)
                    self.assertEqual(describe_schema(conn, count), ddl + ";")
                    self.assertNotIn("items", tables_read)

    def test_positive_count_limits_sample_size(self):
        with closing(sqlite3.connect(":memory:")) as conn:
            conn.execute("CREATE TABLE items (name TEXT)")
            conn.executemany("INSERT INTO items VALUES (?)", [(s,) for s in ("a", "b", "c", "d")])
            lines = describe_schema(conn, 3).splitlines()
            self.assertEqual(sum(line.startswith("--   ") for line in lines), 3)
