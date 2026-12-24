from bill.split import split


def test_even_split():
    assert split(9000, 3) == [3000, 3000, 3000]
