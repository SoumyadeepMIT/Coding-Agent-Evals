from app.customer import Customer


def test_theme_does_not_leak():
    Customer("a").change("theme", "dark")
    assert Customer("b").settings["theme"] == "light"


def test_alerts_do_not_leak():
    a, b = Customer("a"), Customer("b")
    a.set_alert("sms", True)
    assert b.settings["alerts"]["sms"] is False
    assert Customer("c").settings["alerts"] == {"email": True, "sms": False}


def test_saved_values_do_not_leak():
    saved = {"theme": "dark", "alerts": {"email": False}}
    a = Customer("a", saved)
    assert a.settings == {"theme": "dark", "alerts": {"email": False, "sms": False}}
    assert Customer("b").settings == {"theme": "light", "alerts": {"email": True, "sms": False}}
    assert saved == {"theme": "dark", "alerts": {"email": False}}
