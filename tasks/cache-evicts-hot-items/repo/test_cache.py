from cache import Cache


def test_get_and_put():
    c = Cache(2)
    c.put("a", 1)
    assert c.get("a") == 1
    assert c.get("b", 0) == 0
