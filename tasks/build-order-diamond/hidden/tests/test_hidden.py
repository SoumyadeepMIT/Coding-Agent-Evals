import pytest

from build.order import CycleError, build_order


def test_diamond_builds_core_once():
    order = build_order({"app": ["ui", "api"], "ui": ["core"], "api": ["core"]}, "app")
    assert sorted(order) == ["api", "app", "core", "ui"]
    assert order[0] == "core" and order[-1] == "app"


@pytest.mark.parametrize("deps", [
    {"a": ["a"]}, {"a": ["b"], "b": ["c"], "c": ["b"]}, {"a": ["x", "b"], "b": ["x", "a"]},
])
def test_real_cycles(deps):
    with pytest.raises(CycleError):
        build_order(deps, "a")
