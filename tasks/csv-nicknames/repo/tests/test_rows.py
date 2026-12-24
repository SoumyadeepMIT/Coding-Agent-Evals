from contacts.rows import read_row, write_row


def test_plain_and_comma():
    row = ["Ada", "London, UK", ""]
    assert read_row(write_row(row)) == row
