from app.login import LoginService


def test_right_password():
    assert LoginService({"ana": "s3cret"}).login("ana", "s3cret", now=0) == "ok"
