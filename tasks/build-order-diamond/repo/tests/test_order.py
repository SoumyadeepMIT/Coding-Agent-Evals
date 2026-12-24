import pytest

from build.order import CycleError, build_order


def test_chain():
    assert build_order({"app": ["lib"], "lib": ["core"]}, "app") == ["core", "lib", "app"]


def test_cycle():
    with pytest.raises(CycleError):
        build_order({"a": ["b"], "b": ["a"]}, "a")
