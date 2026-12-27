from build import summarize


def test_no_checks_yet():
    assert summarize([
        {"name": "api", "checks": 1000, "ok": 999},
        {"name": "search", "checks": 0, "ok": 0},
    ]) == {"uptime": {"api": 99.9, "search": None}, "state": "ok"}


def test_still_degraded():
    page = summarize([{"name": "search", "checks": 0, "ok": 0}, {"name": "api", "checks": 10, "ok": 5}])
    assert page == {"uptime": {"search": None, "api": 50.0}, "state": "degraded"}


def test_only_new_services():
    assert summarize([{"name": "search", "checks": 0, "ok": 0}])["uptime"] == {"search": None}
