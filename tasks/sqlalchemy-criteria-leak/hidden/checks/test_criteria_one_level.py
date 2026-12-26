"""Criteria added to a relationship with and_() belong to that one relationship load."""

import pytest

from sqlalchemy import Column, ForeignKey, Integer, String, create_engine, select
from sqlalchemy.orm import Session, declarative_base, joinedload, lazyload
from sqlalchemy.orm import relationship, selectinload, subqueryload, with_loader_criteria

Base = declarative_base()
LOADERS = {
    "lazyload": lazyload,
    "joinedload": joinedload,
    "selectinload": selectinload,
    "subqueryload": subqueryload,
}


class Node(Base):
    __tablename__ = "node"
    id = Column(Integer, primary_key=True)
    parent_id = Column(ForeignKey("node.id"))
    data = Column(String)
    friend_id = Column(ForeignKey("node.id"))
    children = relationship("Node", order_by="Node.id", foreign_keys=[parent_id])
    friend = relationship("Node", remote_side=[id], foreign_keys=[friend_id])
    fans = relationship("Node", order_by="Node.id", foreign_keys=[friend_id], viewonly=True)


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        rows = [(1, None, "a"), (2, 1, "a"), (3, 1, "b"), (4, 2, "a"), (5, 2, "b")]
        rows += [(6, 4, "a"), (7, 4, "b")]
        session.add_all([Node(id=i, parent_id=p, data=d) for i, p, d in rows])
        session.flush()
        session.get(Node, 2).friend_id = 3
        session.get(Node, 7).friend_id = 2
        session.commit()
        session.expunge_all()
        yield session
    engine.dispose()


def root(session, *options):
    query = select(Node).where(Node.id == 1).options(*options)
    return session.scalars(query).unique().one()


def tree(node, depth):
    if depth == 0:
        return node.id
    return {node.id: [tree(child, depth - 1) for child in node.children]}


@pytest.mark.parametrize("nested", [None, *LOADERS])
@pytest.mark.parametrize("loader", LOADERS)
def test_only_the_first_level_is_filtered(session, loader, nested):
    option = LOADERS[loader](Node.children.and_(Node.data == "a"))
    if nested:
        option = getattr(option, nested)(Node.children)
    node = root(session, option)
    assert tree(node, 3) == {1: [{2: [{4: [6, 7]}, {5: []}]}]}


@pytest.mark.parametrize("nested", ["lazyload", "joinedload", "selectinload"])
@pytest.mark.parametrize("loader", LOADERS)
def test_each_level_has_its_own_criteria(session, loader, nested):
    option = LOADERS[loader](Node.children.and_(Node.data == "a"))
    option = getattr(option, nested)(Node.children.and_(Node.data == "b"))
    assert tree(root(session, option), 2) == {1: [{2: [5]}]}


@pytest.mark.parametrize("nested", ["lazyload", "joinedload", "selectinload"])
@pytest.mark.parametrize("loader", LOADERS)
def test_criteria_on_the_second_level_only(session, loader, nested):
    option = LOADERS[loader](Node.children)
    option = getattr(option, nested)(Node.children.and_(Node.data == "b"))
    assert tree(root(session, option), 2) == {1: [{2: [5]}, {3: []}]}
    assert [n.id for n in session.get(Node, 4).children] == [6, 7]


@pytest.mark.parametrize("depth, third", [(1, [6, 7]), (2, [6]), (-1, [6])])
def test_recursion_depth(session, depth, third):
    """The criteria apply to every level that the option itself loads."""
    option = selectinload(Node.children.and_(Node.data == "a"), recursion_depth=depth)
    node = root(session, option)
    second = node.children[0].children
    assert [n.id for n in node.children] == [2]
    assert [n.id for n in second] == [4]
    assert [n.id for n in second[0].children] == third


@pytest.mark.parametrize("nested", [None, *LOADERS])
@pytest.mark.parametrize("loader", LOADERS)
def test_other_relationships_are_not_filtered(session, loader, nested):
    """friend and fans lead to the same class, but they are other relationships."""
    for name, expected in [("friend", 3), ("fans", [7])]:
        session.expunge_all()
        option = LOADERS[loader](Node.children.and_(Node.data == "a"))
        if nested:
            option = getattr(option, nested)(getattr(Node, name))
        found = getattr(root(session, option).children[0], name)
        assert ([n.id for n in found] if name == "fans" else found and found.id) == expected


@pytest.mark.parametrize("loader", ["lazyload", "joinedload", "selectinload"])
def test_running_the_same_query_again(session, loader):
    """Statements are cached, so the second value must not see the first."""
    for value, expected in [("a", [2]), ("b", [3]), ("a", [2])]:
        session.expunge_all()
        option = LOADERS[loader](Node.children.and_(Node.data == value))
        node = root(session, option)
        assert [n.id for n in node.children] == expected
        if value == "a":
            assert [n.id for n in node.children[0].children] == [4, 5]


@pytest.mark.parametrize("loader", LOADERS)
def test_with_loader_criteria_still_applies_everywhere(session, loader):
    node = root(
        session,
        LOADERS[loader](Node.children),
        with_loader_criteria(Node, Node.data == "a"),
    )
    assert tree(node, 3) == {1: [{2: [{4: [6]}]}]}


@pytest.mark.parametrize("loader", LOADERS)
def test_both_kinds_of_criteria_together(session, loader):
    node = root(
        session,
        LOADERS[loader](Node.children.and_(Node.id != 3)),
        with_loader_criteria(Node, Node.id != 7),
    )
    assert tree(node, 3) == {1: [{2: [{4: [6]}, {5: []}]}]}

