from build import summarize


def test_ok():
    assert summarize([{"name": "api", "checks": 10, "ok": 10}]) == {"uptime": {"api": 100.0}, "state": "ok"}
