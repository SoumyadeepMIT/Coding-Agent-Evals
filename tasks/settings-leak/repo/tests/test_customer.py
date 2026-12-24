from app.customer import Customer


def test_saved_values_win():
    assert Customer("a", {"theme": "light"}).settings["theme"] == "light"
