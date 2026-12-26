"""Redirects through a real local proxy. The proxy answers for every site itself."""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import urllib3
from urllib3.util.retry import Retry

SECRET = {"Authorization": "secret", "Cookie": "id=1", "X-Other": "kept"}


@pytest.fixture
def server():
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def do_GET(self):
            httpd.seen.append((self.path, dict(self.headers.items())))
            target = httpd.redirects.get(self.path)
            self.send_response(302 if target else 200)
            if target:
                self.send_header("Location", target)
            self.send_header("Content-Length", "0")
            self.end_headers()

        def log_message(self, *args):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    httpd.daemon_threads = True
    httpd.seen, httpd.redirects = [], {}
    httpd.origin = f"http://127.0.0.1:{httpd.server_port}"
    thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    yield httpd
    httpd.shutdown()
    httpd.server_close()


def follow(server, start, *targets, **kwargs):
    url = start
    for target in targets:
        server.redirects[url] = target
        url = urllib3.util.parse_url(target).url if "://" in target else url.rsplit("/", 1)[0] + target
    kwargs.setdefault("headers", dict(SECRET))
    with urllib3.ProxyManager(server.origin) as http:
        assert http.request("GET", start, **kwargs).status == 200
    assert len(server.seen) == len(targets) + 1
    return server.seen


@pytest.mark.parametrize("target", [
    "http://one.test/end", "/end", "http://one.test:80/end", "http://ONE.test/end",
])
def test_same_site_keeps_everything(server, target):
    _, (_, headers) = follow(server, "http://one.test/start", target)
    assert {k: headers.get(k) for k in SECRET} == SECRET
    assert headers["Host"].lower() in ("one.test", "one.test:80")


@pytest.mark.parametrize("target, host", [
    ("http://two.test/end", "two.test"),
    ("http://two.test:8080/end", "two.test:8080"),
    ("http://one.test:8080/end", "one.test:8080"),
    ("http://sub.one.test/end", "sub.one.test"),
])
def test_other_site_gets_no_secrets_and_its_own_host(server, target, host):
    _, (_, headers) = follow(server, "http://one.test/start", target)
    assert "Authorization" not in headers and "Cookie" not in headers
    assert headers["X-Other"] == "kept"
    assert headers["Host"] == host


def test_redirect_to_the_proxy_itself(server):
    _, (_, headers) = follow(server, "http://one.test/start", server.origin + "/end")
    assert "Authorization" not in headers and "Cookie" not in headers
    assert headers["Host"] == server.origin.removeprefix("http://")


def test_chain_of_redirects(server):
    seen = follow(server, "http://one.test/a", "http://one.test/b", "http://two.test/c", "http://two.test/d")
    assert [h["Host"] for _, h in seen] == ["one.test", "one.test", "two.test", "two.test"]
    assert ["Authorization" in h for _, h in seen] == [True, True, False, False]


def test_kept_headers_are_the_callers_choice(server):
    retries = Retry(3, remove_headers_on_redirect=["X-Other"])
    _, (_, headers) = follow(server, "http://one.test/start", "http://two.test/end", retries=retries)
    assert "X-Other" not in headers
    assert headers["Authorization"] == "secret"
    assert headers["Host"] == "two.test"


def test_callers_headers_are_not_changed(server):
    mine = dict(SECRET)
    follow(server, "http://one.test/start", "http://two.test/end", headers=mine)
    assert mine == SECRET


def test_header_dict(server):
    headers = urllib3.HTTPHeaderDict(SECRET)
    headers.add("X-Many", "1")
    headers.add("X-Many", "2")
    _, (_, got) = follow(server, "http://one.test/start", "http://two.test/end", headers=headers)
    assert "Authorization" not in got and got["Host"] == "two.test"


def test_without_a_proxy(server):
    server.redirects["/start"] = server.origin.replace("127.0.0.1", "localhost") + "/other-site"
    server.redirects["/other-site"] = "/end"
    server.redirects["/same"] = "/end"
    headers = {**SECRET, "Host": "custom.test"}
    with urllib3.PoolManager() as http:
        http.request("GET", server.origin + "/start", headers=headers)
        http.request("GET", server.origin + "/same", headers=headers)
    first, second, third, same, same_end = [h for _, h in server.seen]
    assert first["Host"] == "custom.test" and first["Authorization"] == "secret"
    for h in (second, third):
        assert h["Host"] == f"localhost:{server.server_port}" and "Authorization" not in h
    assert same["Host"] == same_end["Host"] == "custom.test"
    assert same_end["Authorization"] == "secret"
