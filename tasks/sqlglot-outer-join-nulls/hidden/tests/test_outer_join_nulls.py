"""Optimized queries must return the same rows as the originals. The queries run in SQLite."""
import sqlite3
import unittest

from sqlglot import exp, optimizer, parse_one


def not_null(kind):
    return exp.DataType.build(kind, nullable=False)


COLUMNS = {"k": "INT", "flag": "BOOLEAN", "v": "INT"}
SCHEMA = {table: {name: not_null(kind) for name, kind in COLUMNS.items()} for table in ("l", "r", "s")}
ROWS = {
    "l": [(1, 0, 1), (2, 1, 1)],
    "r": [(1, 1, 1), (3, 0, 1)],
    "s": [(2, 1, 1), (3, 1, 1)],
}


class TestOuterJoinNulls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = sqlite3.connect(":memory:")
        for table, rows in ROWS.items():
            cls.db.execute(f"CREATE TABLE {table} (k INT NOT NULL, flag INT NOT NULL, v INT NOT NULL)")
            cls.db.executemany(f"INSERT INTO {table} VALUES (?, ?, ?)", rows)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def check(self, *queries):
        for sql in queries:
            with self.subTest(sql=sql):
                optimized = optimizer.optimize(
                    parse_one(sql, read="sqlite"), schema=SCHEMA, dialect="sqlite", constant_propagation=True
                ).sql("sqlite")
                self.assertCountEqual(
                    self.db.execute(optimized).fetchall(), self.db.execute(sql).fetchall(), optimized
                )

    def test_reported_query(self):
        self.check("SELECT l.k FROM l LEFT JOIN r ON l.k = r.k WHERE r.flag OR NOT r.flag")

    def test_right_and_full_joins(self):
        self.check(
            "SELECT r.k FROM l RIGHT JOIN r ON l.k = r.k WHERE l.flag OR NOT l.flag",
            "SELECT l.k FROM l FULL JOIN r ON l.k = r.k WHERE r.flag OR NOT r.flag",
            "SELECT r.k FROM l FULL JOIN r ON l.k = r.k WHERE l.flag OR NOT l.flag",
        )

    def test_several_joins(self):
        self.check(
            # The RIGHT JOIN can leave both tables before it without a match
            "SELECT s.k FROM l JOIN r ON l.k = r.k RIGHT JOIN s ON s.k = l.k WHERE l.flag OR NOT l.flag",
            "SELECT s.k FROM l JOIN r ON l.k = r.k RIGHT JOIN s ON s.k = l.k WHERE r.flag OR NOT r.flag",
            "SELECT l.k FROM l LEFT JOIN r ON l.k = r.k LEFT JOIN s ON l.k = s.k WHERE r.flag OR NOT r.flag",
            "SELECT l.k FROM l LEFT JOIN (r JOIN s ON r.k = s.k) ON l.k = r.k WHERE s.flag OR NOT s.flag",
        )

    def test_projections(self):
        self.check(
            "SELECT l.k, r.k = 1 AND r.k <> 1 AS c FROM l LEFT JOIN r ON l.k = r.k",
            "SELECT l.k, r.k = 1 OR r.k <> 1 AS c FROM l LEFT JOIN r ON l.k = r.k",
        )

    def test_subqueries_and_ctes(self):
        self.check(
            "SELECT q.k FROM (SELECT l.k, r.flag FROM l LEFT JOIN r ON l.k = r.k LIMIT 10) AS q "
            "WHERE q.flag OR NOT q.flag",
            "WITH q AS (SELECT l.k, r.flag FROM l LEFT JOIN r ON l.k = r.k LIMIT 10) "
            "SELECT q.k FROM q WHERE q.flag OR NOT q.flag",
            "SELECT l.k FROM l LEFT JOIN (SELECT k, flag FROM r LIMIT 10) AS q ON l.k = q.k "
            "WHERE q.flag OR NOT q.flag",
        )

    def test_values_computed_from_a_joined_table(self):
        self.check(
            "SELECT q.k, q.v = 2 AND q.v <> 2 AS c FROM "
            "(SELECT l.k, l.v + r.v AS v FROM l LEFT JOIN r ON l.k = r.k LIMIT 10) AS q",
        )

    def test_unions(self):
        self.check(
            "SELECT q.v = 1 AND q.v <> 1 AS c FROM (SELECT l.v FROM l UNION ALL "
            "SELECT r.v FROM l LEFT JOIN r ON l.k = r.k) AS q",
        )

    def test_columns_that_cannot_be_null_are_still_simplified(self):
        for sql in (
            "SELECT l.k FROM l WHERE l.flag OR NOT l.flag",
            "SELECT l.k FROM l JOIN r ON l.k = r.k WHERE r.flag OR NOT r.flag",
            "SELECT l.k FROM l LEFT JOIN r ON l.k = r.k WHERE l.flag OR NOT l.flag",
            "SELECT r.k FROM l RIGHT JOIN r ON l.k = r.k WHERE r.flag OR NOT r.flag",
        ):
            with self.subTest(sql=sql):
                optimized = optimizer.optimize(parse_one(sql), schema=SCHEMA)
                self.assertIsNone(optimized.args.get("where"), optimized.sql())

    def test_the_schema_is_not_changed(self):
        self.check("SELECT l.k FROM l LEFT JOIN r ON l.k = r.k WHERE r.flag OR NOT r.flag")
        for columns in SCHEMA.values():
            for kind in columns.values():
                self.assertIs(kind.args.get("nullable"), False)


if __name__ == "__main__":
    unittest.main()
