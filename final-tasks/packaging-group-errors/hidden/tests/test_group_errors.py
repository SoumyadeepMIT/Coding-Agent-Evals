import random
import re

import pytest

from packaging.dependency_groups import (
    CyclicDependencyGroup,
    DependencyGroupResolver,
    resolve_dependency_groups,
)
from packaging.errors import ExceptionGroup


def errors_of(call):
    with pytest.raises(ExceptionGroup) as info:
        call()
    return list(info.value.exceptions)


def random_table(rng):
    """A table without cycles: a group only includes groups with a higher number."""
    count = rng.randint(3, 8)
    table = {}
    for i in range(count):
        items = [f"pkg{rng.randrange(20)}" for _ in range(rng.randint(0, 2))]
        items += [f"!! bad{i}-{k}" for k in range(rng.choice([0, 0, 1, 2]))]
        if i + 1 < count:
            items += [
                {"include-group": rng.choice(["G{}", "g{}"]).format(rng.randrange(i + 1, count))}
                for _ in range(rng.randint(0, 3))
            ]
        rng.shuffle(items)
        table[f"g{i}"] = items
    return table


def reachable(table, start):
    seen, todo = set(), [start]
    while todo:
        name = todo.pop()
        if name not in seen:
            seen.add(name)
            todo += [i["include-group"].lower() for i in table[name] if isinstance(i, dict)]
    return seen


def flatten(table, name):
    result = []
    for item in table[name]:
        result += flatten(table, item["include-group"].lower()) if isinstance(item, dict) else [item]
    return result


@pytest.mark.parametrize("seed", range(120))
def test_every_problem_once(seed):
    rng = random.Random(seed)
    table = random_table(rng)
    resolver = DependencyGroupResolver(table)
    names = list(table) * 2
    rng.shuffle(names)
    for name in names:
        bad = sorted(i for g in reachable(table, name) for i in table[g] if isinstance(i, str) and i[0] == "!")
        if bad:
            for call in (lambda: resolver.resolve(name), lambda: resolve_dependency_groups(table, name)):
                found = sorted(re.search(r"!! bad\d+-\d+", str(e)).group() for e in errors_of(call))
                assert found == bad
        else:
            assert [str(r) for r in resolver.resolve(name)] == flatten(table, name)


def test_cycle_is_reported_from_each_group():
    table = {"a": [{"include-group": "B"}], "b": [{"include-group": "c"}], "c": [{"include-group": "a"}]}
    resolver = DependencyGroupResolver(table)
    for name in ["a", "b", "c", "a"]:
        (error,) = errors_of(lambda: resolver.resolve(name))
        assert isinstance(error, CyclicDependencyGroup)
        assert error.requested_group == name


def test_shared_group_is_not_a_cycle():
    table = {
        "top": [{"include-group": "left"}, {"include-group": "right"}],
        "left": [{"include-group": "right"}, "one"],
        "right": ["two"],
    }
    resolver = DependencyGroupResolver(table)
    assert [str(r) for r in resolver.resolve("top")] == ["two", "one", "two"]
    assert [str(r) for r in resolver.resolve("right")] == ["two"]
