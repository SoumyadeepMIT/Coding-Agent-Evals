"""optimize() must not change the rows of a query, whatever way its joins are nested.

Every query runs in SQLite before and after optimize(), and the rows must be the same.
"""

import itertools
import sqlite3

import pytest

from sqlglot import exp, parse_one
from sqlglot.optimizer import optimize

TABLES = {
    "r": ("a", "b", [(1, 1), (2, None), (3, 3), (4, 1)]),
    "s": ("a", "c", [(1, 1), (2, 3), (5, 1), (None, 2)]),
    "t": ("a", "d", [(1, 3), (3, 1), (5, None), (6, 1)]),
}
SCHEMA = {name: {a: "INT", b: "INT"} for name, (a, b, _) in TABLES.items()}
JOINS = ("JOIN", "LEFT JOIN", "RIGHT JOIN", "FULL JOIN")


@pytest.fixture(scope="module")
def db():
    if sqlite3.sqlite_version_info < (3, 39):
        pytest.skip("this SQLite has no RIGHT and FULL JOIN")
    conn = sqlite3.connect(":memory:")
    for name, (a, b, rows) in TABLES.items():
        conn.execute(f"CREATE TABLE {name} ({a} INT, {b} INT)")
        conn.executemany(f"INSERT INTO {name} VALUES (?, ?)", rows)
    yield conn
    conn.close()


def rows(db, sql):
    return sorted(db.execute(sql).fetchall(), key=lambda row: [(v is None, v or 0) for v in row])


def check(db, queries):
    wrong = []
    for sql in queries:
        optimized = optimize(sql, schema=SCHEMA, read="sqlite").sql("sqlite")
        if rows(db, sql) != rows(db, optimized):
            wrong.append(f"{sql}\n  became {optimized}")
    assert not wrong, f"{len(wrong)} queries return different rows, for example:\n" + "\n".join(
        wrong[:3]
    )


def sources(filtered):
    """Three sources x, y, z. The filtered ones are subqueries with a WHERE."""
    out = []
    for alias, table in zip("xyz", "rst"):
        column = TABLES[table][1]
        if alias in filtered:
            out.append(f"(SELECT a, {column} AS v FROM {table} WHERE {column} = 1) AS {alias}")
        else:
            out.append(f"(SELECT a, {column} AS v FROM {table}) AS {alias}")
    return out


SHAPES = {
    "flat": "{x} {j1} {y} ON x.a = y.a {j2} {z} ON x.a = z.a",
    "group_first": "({x} {j1} {y} ON x.a = y.a) {j2} {z} ON x.a = z.a",
    "group_first_other_key": "({x} {j1} {y} ON x.a = y.a) {j2} {z} ON y.a = z.a",
    "group_last": "{x} {j1} ({y} {j2} {z} ON y.a = z.a) ON x.a = y.a",
    "group_last_other_key": "{x} {j1} ({y} {j2} {z} ON y.a = z.a) ON x.a = z.a",
    "group_all": "({x} {j1} {y} ON x.a = y.a {j2} {z} ON x.a = z.a)",
    "double_parentheses": "(({x} {j1} {y} ON x.a = y.a)) {j2} {z} ON x.a = z.a",
}
SELECT = "SELECT x.a AS xa, x.v AS xv, y.a AS ya, y.v AS yv, z.a AS za, z.v AS zv FROM "


@pytest.mark.parametrize("shape", SHAPES)
@pytest.mark.parametrize("filtered", ["x", "y", "z"])
def test_filter_inside_a_subquery(db, shape, filtered):
    x, y, z = sources(filtered)
    check(
        db,
        [
            SELECT + SHAPES[shape].format(x=x, y=y, z=z, j1=j1, j2=j2)
            for j1, j2 in itertools.product(JOINS, JOINS)
        ],
    )


@pytest.mark.parametrize("shape", SHAPES)
@pytest.mark.parametrize("where", ["x.v = 1", "y.v = 1", "z.v = 1", "y.v IS NULL"])
def test_filter_in_the_outer_where(db, shape, where):
    x, y, z = sources("")
    check(
        db,
        [
            SELECT + SHAPES[shape].format(x=x, y=y, z=z, j1=j1, j2=j2) + f" WHERE {where}"
            for j1, j2 in itertools.product(JOINS, JOINS)
        ],
    )


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT x.a, y.v FROM r AS x JOIN (SELECT a, c AS v FROM s WHERE c = 1) AS y ON x.a = y.a",
        "SELECT x.v, y.c FROM (SELECT a, b AS v FROM r WHERE b = 1) AS x LEFT JOIN s AS y ON x.a = y.a",
        "SELECT x.v, y.v FROM (SELECT a, b AS v FROM r) AS x RIGHT JOIN (SELECT a, c AS v FROM s) AS y ON x.a = y.a",
    ],
)
def test_subqueries_that_are_safe_to_merge_still_are(db, sql):
    check(db, [sql])
    assert not optimize(parse_one(sql), schema=SCHEMA).find(exp.Subquery)


def test_filters_that_are_safe_to_push_down_still_are():
    sql = (
        "SELECT x.a, y.c FROM (SELECT DISTINCT a FROM r) AS x "
        "LEFT JOIN s AS y ON x.a = y.a WHERE x.a > 1"
    )
    optimized = optimize(parse_one(sql), schema=SCHEMA)
    distinct = next(s for s in optimized.find_all(exp.Select) if s.args.get("distinct"))
    assert distinct.args.get("where")
