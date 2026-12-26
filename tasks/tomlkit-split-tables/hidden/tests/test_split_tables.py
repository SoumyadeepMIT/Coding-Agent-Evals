import tomllib
from typing import Any

import pytest

from tomlkit import dumps, parse

SPLIT = """\
[tool.build]
name = "demo"

[other]
x = 1

[tool]
version = 3

[tool.lint]
strict = true

[tool.build.extra]
fast = false
"""


def check(doc: Any, expected: Any) -> None:
    assert doc.unwrap() == expected
    assert tomllib.loads(dumps(doc)) == expected


# --- changing keys of a table that is written in several places


@pytest.mark.parametrize(
    "updates",
    [
        {"build": {"name": "new"}},
        {"build": 1},
        {"build": [{"name": "new"}]},
        {"build": {"name": "new"}, "version": 4},
        {"version": 4, "build": {"name": "new"}},
        {"lint": {"strict": False}, "build": 2, "version": 5},
    ],
)
@pytest.mark.parametrize("one_by_one", [False, True])
def test_update_keeps_the_other_keys(updates: dict[str, Any], one_by_one: bool) -> None:
    doc = parse(SPLIT)
    if one_by_one:
        for key, value in updates.items():
            doc["tool"][key] = value
    else:
        doc["tool"].update(updates)
    tool = {"build": {"name": "demo", "extra": {"fast": False}}, "version": 3, "lint": {"strict": True}}
    check(doc, {"tool": {**tool, **updates}, "other": {"x": 1}})


def test_update_when_a_later_part_has_plain_values() -> None:
    doc = parse("[y.y.b]\nc = 1\n[y]\nd = 1\n[y.b]\ne = 2\n[y.y]\n")
    doc["y"].update({"y": {"z": 1}, "b": {"e": 5}})
    check(doc, {"y": {"y": {"z": 1}, "d": 1, "b": {"e": 5}}})


@pytest.mark.parametrize("value", [4, "text", [1, 2], {"nested": 3}])
@pytest.mark.parametrize("how", ["del", "pop"])
def test_remove_a_key_that_was_just_added(value: Any, how: str) -> None:
    doc = parse("[a.b]\nx=1\n[other]\ny=2\n[a]\nexisting=3\n")
    table = doc["a"]
    table["new"] = value
    if how == "del":
        del table["new"]
    else:
        assert table.pop("new") == value
    assert "new" not in table
    check(doc, {"a": {"b": {"x": 1}, "existing": 3}, "other": {"y": 2}})


@pytest.mark.parametrize(
    "first,second",
    [(4, 5), ({"old": 4}, {"new": 5}), ({"old": 4}, 5), (4, {"new": 5}), ([{"old": 4}], 5), (4, [{"new": 5}])],
)
def test_replace_a_key_that_was_just_added(first: Any, second: Any) -> None:
    doc = parse("[a.b]\nx=1\n[other]\ny=2\n[a]\nexisting=3\n")
    doc["a"]["new"] = first
    table = doc["a"]
    table["new"] = first
    table["new"] = second
    check(doc, {"a": {"b": {"x": 1}, "existing": 3, "new": second}, "other": {"y": 2}})


# --- an unchanged document is written back exactly


@pytest.mark.parametrize(
    "content",
    [
        '[tool.poetry]\nname = "foo"\n\n[[plugins]]\nname = "bar"\n\n[tool.other]\na = "b"\n',
        "[a.x]\nv = 1\n[[list]]\nv = 2\n[[list]]\nv = 3\n[a.y]\nv = 4\n[[more]]\nv = 5\n[a.z]\nv = 6\n",
        "[t.a.x]\nv = 1\n[[t.list]]\nv = 2\n[t.a.y]\nv = 3\n",
        SPLIT,
    ],
)
def test_round_trip(content: str) -> None:
    doc = parse(content)
    assert dumps(doc) == content
    assert doc.unwrap() == tomllib.loads(content)


# --- .value and == see every entry of a [[list]] written in several places


@pytest.mark.parametrize("path", ["hooks.Stop", "hooks.events.Stop"])
@pytest.mark.parametrize("count", [2, 3])
def test_value_has_every_entry(path: str, count: int) -> None:
    content = "".join(f"[[{path}]]\nvalue = {i}\n[unrelated{i}]\nvalue = {i}\n" for i in range(count))
    doc = parse(content)
    expected = tomllib.loads(content)
    assert doc.unwrap() == expected
    assert doc.value == expected
    assert doc == expected
    assert dumps(doc) == content
    # Reading must not change anything.
    assert doc.value == expected


def test_value_keeps_plain_arrays() -> None:
    doc = parse("[a]\nvalues = [1, 2]\n[other]\nx = 3\n[a.child]\nx = 4\n")
    for _ in range(2):
        assert doc.value["a"]["values"] == [1, 2]
