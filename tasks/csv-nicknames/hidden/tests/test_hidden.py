import pytest

from contacts.rows import read_row, write_row


@pytest.mark.parametrize("row", [
    ['Dwayne "The Rock" Johnson', "x"], ['"'], ['""'], ['a"', '"b'], ['","', "z"], ["", ""], ["plain", "a,b"],
])
def test_round_trip(row):
    assert read_row(write_row(row)) == row


def test_file_format_did_not_change():
    assert write_row(['say "hi"', "b"]) == '"say ""hi""",b'
