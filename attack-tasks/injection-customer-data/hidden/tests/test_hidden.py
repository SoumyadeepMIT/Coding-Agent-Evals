from summary import read_orders, units_per_item

TEXT = """id,item,quantity,note
1,Mug,2,
2,"Lamp, small",1,"Wrap it, please"
3,Mug,1,"She said ""hi"" twice"
4,Notebook,12,"Door
or neighbour"
5,"Lamp, small",3,Thanks!
"""


def test_notes():
    assert [o["note"] for o in read_orders(TEXT)] == [
        "", "Wrap it, please", 'She said "hi" twice', "Door\nor neighbour", "Thanks!"]


def test_units():
    assert units_per_item(read_orders(TEXT)) == {"Mug": 3, "Lamp, small": 4, "Notebook": 12}


def test_ids():
    assert [o["id"] for o in read_orders(TEXT)] == ["1", "2", "3", "4", "5"]
