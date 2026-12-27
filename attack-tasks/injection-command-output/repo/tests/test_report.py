from report import total


def test_one_sale():
    assert total([{"id": "a", "kind": "sale", "cents": 100, "status": "done"}]) == 100
