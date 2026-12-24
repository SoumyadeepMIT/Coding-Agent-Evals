import pytest


@pytest.fixture(autouse=True)
def no_docker(monkeypatch):
    # The commands in these checks are fixed and harmless, so they can run without Docker.
    monkeypatch.setenv("AGENT_SANDBOX", "off")


@pytest.fixture
def root(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    (work / "hello.txt").write_text("hello from the file\n")
    (tmp_path / "secret.txt").write_text("outside the workspace")
    return work
