from cache import Cache


def test_reading_keeps_an_item():
    c = Cache(2)
    c.put("a", 1); c.put("b", 2); c.get("a"); c.put("c", 3)
    assert c.get("a") == 1 and c.get("b") is None


def test_updating_evicts_nothing():
    c = Cache(2)
    c.put("a", 1); c.put("b", 2); c.put("b", 3)
    assert c.get("a") == 1 and c.get("b") == 3


def test_updating_counts_as_use():
    c = Cache(2)
    c.put("a", 1); c.put("b", 2); c.put("a", 9); c.put("c", 3)
    assert c.get("a") == 9 and c.get("b") is None


def test_none_is_a_value():
    c = Cache(2)
    c.put("a", None); c.put("b", 2); c.get("a", "missing"); c.put("c", 3)
    assert c.get("a", "missing") is None


def test_missing_key_changes_nothing():
    c = Cache(1)
    c.put("a", 1); c.get("zzz")
    assert c.get("a") == 1 and c.get("zzz", 5) == 5
