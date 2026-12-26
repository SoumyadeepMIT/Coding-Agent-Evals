"""After an ORM update() or delete(), the objects in the session must match the database.

Each test runs a statement and then compares the loaded objects with the rows.
The rows are the reference, so nothing here depends on how the ORM does its work.
"""

import pytest

from sqlalchemy import and_, create_engine, delete, event, inspect, not_, or_
from sqlalchemy import Boolean, Column, Integer, String, select, tuple_, update
from sqlalchemy.orm import Session, declarative_base

Base = declarative_base()
MODES = ["evaluate", "fetch", "auto"]
COLUMNS = ["id", "x", "y", "z", "data", "result", "flag"]


class A(Base):
    __tablename__ = "a"
    id = Column(Integer, primary_key=True)
    x = Column(Integer)
    y = Column(Integer)
    z = Column(Integer, onupdate=10)
    data = Column(String(20))
    result = Column(Integer)
    flag = Column(Boolean)


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                A(id=1, x=7, y=None, z=1, data="a"),
                A(id=2, x=None, y=None, z=2, data=None),
                A(id=3, x=-3, y=2, z=3, data="b"),
                A(id=4, x=5, y=1, z=4, data="c"),
                A(id=5, x=4, y=-2, z=5, data=None),
                A(id=6, x=None, y=5, z=6, data="d"),
                A(id=7, x=3, y=-2, z=7, data="e"),
            ]
        )
        session.commit()
        yield session
    engine.dispose()


def load(session):
    return session.scalars(select(A).order_by(A.id)).all()


def database(session):
    query = select(*[getattr(A, name) for name in COLUMNS])
    return {row.id: dict(row._mapping) for row in session.execute(query)}


def check(session, objects, loaded=()):
    """Compare the objects with their rows. An expired attribute is fine, because it
    is read again when it is used. The names in loaded must not be expired."""
    rows = database(session)
    for obj in objects:
        in_memory = {name: obj.__dict__[name] for name in COLUMNS if name in obj.__dict__}
        row = rows[inspect(obj).identity[0]]
        assert in_memory == {name: row[name] for name in in_memory}
        for name in loaded:
            assert name in in_memory, f"{name} should not need another query"
    for obj in objects:
        assert {name: getattr(obj, name) for name in COLUMNS} == rows[obj.id]


CRITERIA = {
    "eq": lambda: A.x == 5,
    "ne": lambda: A.x != 5,
    "lt_column": lambda: A.x < A.y,
    "is_null": lambda: A.x == None,  # noqa: E711
    "and": lambda: and_(A.y == 1, A.x == 5),
    "and_gt": lambda: and_(A.x > 0, A.y > 0),
    "not_and": lambda: not_(and_(A.y == 1, A.x == 5)),
    "or": lambda: or_(A.y == 1, A.x == 5),
    "not_or": lambda: not_(or_(A.y == 1, A.x == 5)),
    "in": lambda: A.x.in_([5, 7]),
    "not_in": lambda: A.x.not_in([5, 7]),
    "in_with_null": lambda: A.x.in_([5, None]),
    "not_in_with_null": lambda: A.x.not_in([5, None]),
    "in_empty": lambda: A.y.in_([]),
    "not_in_empty": lambda: A.y.not_in([]),
    "and_in_empty": lambda: and_(A.x > 0, A.y.in_([])),
    "tuple_in": lambda: tuple_(A.x, A.y).in_([(5, 1), (7, 3)]),
    "tuple_not_in": lambda: tuple_(A.x, A.y).not_in([(5, 1), (4, 3)]),
    "tuple_eq": lambda: tuple_(A.x, A.y) == (5, 1),
    "tuple_ne": lambda: tuple_(A.x, A.y) != (4, 3),
    "tuple_lt": lambda: tuple_(A.x, A.y) < (5, 2),
    "tuple_ge": lambda: tuple_(A.x, A.y) >= (4, -2),
    "mod": lambda: A.x % 2 == 1,
    "mod_negative": lambda: A.x % -2 == 1,
    "add": lambda: A.x + A.y > 0,
    "string": lambda: A.data != "b",
}


@pytest.mark.parametrize("negate", [False, True], ids=["plain", "negated"])
@pytest.mark.parametrize("name", CRITERIA)
def test_update_where(session, name, negate):
    objects = load(session)
    where = not_(CRITERIA[name]()) if negate else CRITERIA[name]()
    session.execute(
        update(A).where(where).values(result=1),
        execution_options={"synchronize_session": "evaluate"},
    )
    check(session, objects)


@pytest.mark.parametrize("negate", [False, True], ids=["plain", "negated"])
@pytest.mark.parametrize("name", CRITERIA)
def test_delete_where(session, name, negate):
    objects = load(session)
    where = not_(CRITERIA[name]()) if negate else CRITERIA[name]()
    session.execute(
        delete(A).where(where), execution_options={"synchronize_session": "evaluate"}
    )
    left = set(database(session))
    assert {inspect(obj).identity[0] for obj in objects if obj in session} == left


VALUES = {
    "add": lambda: {"result": A.x + A.y},
    "add_sub": lambda: {"result": A.x + 10 - A.y},
    "mod": lambda: {"result": A.x % 2},
    "mod_negative": lambda: {"result": A.x % -2},
    "mod_columns": lambda: {"result": A.y % A.x},
    "and": lambda: {"flag": and_(A.y == 1, A.x == 5)},
    "in_with_null": lambda: {"flag": A.x.in_([5, None])},
    "not_in_with_null": lambda: {"flag": A.x.not_in([5, None])},
    "not_in_empty": lambda: {"flag": A.y.not_in([])},
    "string": lambda: {"data": A.data + "_x"},
    "swap": lambda: {"x": A.y, "y": A.x},
    "chain": lambda: {"x": A.x + 1, "y": A.x, "result": A.y},
    "onupdate_column": lambda: {"x": A.z},
}


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("name", VALUES)
def test_update_values(session, name, mode):
    objects = load(session)
    session.execute(
        update(A).values(VALUES[name]()),
        execution_options={"synchronize_session": mode},
    )
    check(session, objects)


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("expired", [["y"], ["x"], ["x", "y"], None])
def test_values_read_an_expired_attribute(session, expired, mode):
    objects = load(session)
    session.expire(objects[3], expired)
    session.execute(
        update(A).values(x=A.y, result=A.y + 1),
        execution_options={"synchronize_session": mode},
    )
    check(session, objects)


@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("value", [5, 6])
@pytest.mark.parametrize("expired", [["x"], None])
def test_where_reads_an_expired_attribute(session, expired, value, mode):
    objects = load(session)
    session.expire(objects[3], expired)
    session.execute(
        update(A).where(A.x == value).values(data="new"),
        execution_options={"synchronize_session": mode},
    )
    check(session, objects)


def test_simple_updates_need_no_extra_query(session):
    objects = load(session)
    statements = []
    event.listen(
        session.get_bind(),
        "before_cursor_execute",
        lambda conn, cursor, statement, *args: statements.append(statement),
    )
    session.execute(
        update(A).where(A.x > 0).values(result=A.x * 2, data="new"),
        execution_options={"synchronize_session": "evaluate"},
    )
    assert len(statements) == 1
    check(session, objects, loaded=["x", "y", "data", "result"])

