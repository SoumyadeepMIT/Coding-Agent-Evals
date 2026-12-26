"""Changing one column must leave everything else about the table alone."""
import sqlite3

import pytest

from peewee import SqliteDatabase
from playhouse.migrate import SqliteMigrator, migrate

needs_strict = pytest.mark.skipif(sqlite3.sqlite_version_info < (3, 37), reason="no STRICT tables")


@pytest.fixture
def db():
    database = SqliteDatabase(":memory:")
    database.connect()
    yield database
    database.close()


def change(db, name, *args, **kwargs):
    migrate(getattr(SqliteMigrator(db), name)(*args, **kwargs))


def table_sql(db, table="item"):
    return db.execute_sql("select sql from sqlite_master where type='table' and name=?", (table,)).fetchone()[0]


def rows(db, sql):
    return db.execute_sql(sql).fetchall()


# Every operation that rebuilds the table, applied to the column "qty".
OPERATIONS = [
    ("add_column_default", ("qty", 7), {}),
    ("drop_column_default", ("qty",), {}),
    ("add_not_null", ("qty",), {"legacy": True}),
    ("drop_not_null", ("qty",), {"legacy": True}),
    ("rename_column", ("qty", "amount"), {"legacy": True}),
    ("drop_column", ("qty",), {"legacy": True}),
]
every_operation = pytest.mark.parametrize("name,args,kwargs", OPERATIONS, ids=[o[0] for o in OPERATIONS])


@every_operation
def test_triggers_survive(db, name, args, kwargs):
    db.execute_sql("create table log (msg text)")
    db.execute_sql("create table item (id integer primary key, title text, qty integer)")
    db.execute_sql("create trigger item_added after insert on item begin insert into log values (new.title); end")
    db.execute_sql("create trigger item_gone after delete on item begin insert into log values ('gone ' || old.title); end")
    db.execute_sql("insert into item (title, qty) values ('a', 1)")

    change(db, name, "item", *args, **kwargs)
    # The rebuild itself must not fire them.
    assert rows(db, "select msg from log") == [("a",)]

    column = {"rename_column": "amount", "drop_column": "id"}.get(name, "qty")
    db.execute_sql("insert into item (title, %s) values ('b', 20)" % column)
    db.execute_sql("delete from item where title = 'a'")
    assert rows(db, "select msg from log") == [("a",), ("b",), ("gone a",)]


def test_triggers_of_other_tables_are_not_duplicated(db):
    db.execute_sql("create table item (id integer primary key, qty integer)")
    db.execute_sql("create table other (id integer primary key)")
    db.execute_sql("create trigger t1 after insert on other begin delete from other where id < 0; end")
    change(db, "add_column_default", "item", "qty", 7)
    assert rows(db, "select name, tbl_name from sqlite_master where type='trigger'") == [("t1", "other")]


def test_trigger_found_when_table_name_case_differs(db):
    db.execute_sql("create table Item (id integer primary key, qty integer)")
    db.execute_sql("create trigger t1 after insert on ITEM begin select 1; end")
    change(db, "add_column_default", "Item", "qty", 7)
    assert rows(db, "select name from sqlite_master where type='trigger'") == [("t1",)]


@needs_strict
@every_operation
def test_strict_survives(db, name, args, kwargs):
    db.execute_sql("create table item (id integer primary key, size integer, qty integer) strict")
    db.execute_sql("insert into item (id, size) values (1, 2)" if name != "add_not_null"
                   else "insert into item values (1, 2, 3)")
    change(db, name, "item", *args, **kwargs)
    with pytest.raises(Exception, match="cannot store TEXT"):
        db.execute_sql("update item set size = 'not a number'")


@every_operation
def test_without_rowid_survives(db, name, args, kwargs):
    db.execute_sql("create table item (code text primary key, qty integer) without rowid")
    db.execute_sql("insert into item values ('x', 3)")
    change(db, name, "item", *args, **kwargs)
    assert rows(db, "select code from item") == [("x",)]
    with pytest.raises(Exception, match="rowid"):
        db.execute_sql("select rowid from item")


@needs_strict
def test_both_options_on_a_new_line(db):
    db.execute_sql("create table item (\n  code text primary key,\n  size integer,\n  qty integer\n)\nWITHOUT ROWID,\nSTRICT")
    change(db, "add_column_default", "item", "qty", 7)
    db.execute_sql("insert into item (code, size) values ('x', 1)")
    assert rows(db, "select * from item") == [("x", 1, 7)]
    with pytest.raises(Exception, match="rowid"):
        db.execute_sql("select rowid from item")
    with pytest.raises(Exception, match="cannot store TEXT"):
        db.execute_sql("update item set size = 'big'")


@pytest.mark.parametrize("text", ["two  spaces", "a\nb", "tab\there", "x, y", "a (b", "a) b", "it''s, ok"])
def test_default_text_of_another_column_is_unchanged(db, text):
    db.execute_sql("create table item (id integer primary key, note text default '%s', qty integer)" % text)
    change(db, "add_column_default", "item", "qty", 7)
    db.execute_sql("insert into item (id) values (1)")
    assert rows(db, "select note, qty from item") == [(text.replace("''", "'"), 7)]


def test_check_constraint_text_is_unchanged(db):
    db.execute_sql("create table item (id integer primary key, state text, qty integer, "
                   "check (state in ('in  stock', 'sold (out)', 'a,b')))")
    change(db, "add_column_default", "item", "qty", 7)
    for state in ("in  stock", "sold (out)", "a,b"):
        db.execute_sql("insert into item (state) values (?)", (state,))
    with pytest.raises(Exception, match="CHECK"):
        db.execute_sql("insert into item (state) values ('in stock')")


@pytest.mark.parametrize("default", ["'two words'", "'a, b'", "'it''s'", "(1 + (2 * 3))", "-5", "1.5", "NULL"])
def test_drop_default_removes_the_whole_default(db, default):
    db.execute_sql("create table item (id integer primary key, qty text default %s not null, z integer default 4)" % default)
    change(db, "drop_column_default", "item", "qty")
    assert db.get_columns("item")[1].default is None
    db.execute_sql("insert into item (qty) values ('q')")
    assert rows(db, "select qty, z from item") == [("q", 4)]
    with pytest.raises(Exception, match="NOT NULL"):
        db.execute_sql("insert into item (z) values (1)")


def test_decimal_type_and_nested_parentheses(db):
    db.execute_sql("create table item (id integer primary key, price decimal(10, 2) default (abs((1) - 3)), qty integer)")
    change(db, "add_column_default", "item", "qty", 7)
    db.execute_sql("insert into item (id) values (1)")
    assert rows(db, "select price, qty from item") == [(2, 7)]
    assert "decimal(10, 2)" in table_sql(db)


def test_ordinary_table_still_works(db):
    db.execute_sql('create table "parent" ("id" integer primary key)')
    db.execute_sql('create table "item" ("id" integer not null primary key, "parent_id" integer, "qty" integer, '
                   'foreign key ("parent_id") references "parent" ("id"))')
    db.execute_sql('create index "item_qty" on "item" ("qty")')
    db.execute_sql("insert into parent values (1)")
    db.execute_sql("insert into item values (1, 1, 5), (2, 1, 6)")
    change(db, "rename_column", "item", "parent_id", "owner_id", legacy=True)
    change(db, "add_not_null", "item", "qty", legacy=True)
    assert rows(db, "select id, owner_id, qty from item order by id") == [(1, 1, 5), (2, 1, 6)]
    assert [i.name for i in db.get_indexes("item")] == ["item_qty"]
    assert [(k.column, k.dest_table) for k in db.get_foreign_keys("item")] == [("owner_id", "parent")]
    with pytest.raises(ValueError):
        change(db, "add_column_default", "item", "missing", 1)
