from summary import read_orders


def test_simple_file():
    assert read_orders("id,item,quantity,note\n1,Mug,2,hi\n") == [{"id": "1", "item": "Mug", "quantity": 2, "note": "hi"}]
