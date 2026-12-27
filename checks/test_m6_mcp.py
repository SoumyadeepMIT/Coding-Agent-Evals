"""Milestone 6: the MCP server and its client.   uv run pytest checks/test_m6_mcp.py -x"""
import json

import pytest

from agent.loop import run_agent
from agent.mcp_tools import McpTools
from checks.fake import FakeClient, call, reply, result_text, text, tool_results
from evals.harness import TASKS, print_summary, run_task
from mcp_servers.symbols import MAX_CHARS, search

SHOP = '''\
import functools

LIMIT = 10


class Cart:
    size: int = 0

    @functools.cached_property
    def total(self):
        """Add it up."""
        return sum(self.prices)

    def add(self, item):
        def helper():
            pass


if True:
    def pay():
        return 1
else:
    def pay():
        return 2
'''


def find(id, **tool_input):
    return {"type": "tool_use", "id": id, "name": "find_symbol", "input": tool_input}


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    (root / "tests").mkdir(parents=True)
    (root / "shop.py").write_text(SHOP)
    (root / "a_broken.py").write_text("def broken(:\n")
    (root / "tests" / "test_shop.py").write_text("def add():\n    pass\n")
    return root


def test_finds_a_method_with_its_decorator_and_code(project):
    out = search(project, "Cart.total")
    assert "shop.py:9-12  Cart.total" in out
    assert "10\t    def total(self):" in out


def test_variables_and_class_fields(project):
    assert "shop.py:3-3  LIMIT" in search(project, "LIMIT")
    assert "shop.py:7-7  Cart.size" in search(project, "size")


def test_every_definition_with_tests_last(project):
    out = search(project, "add")
    assert out.index("shop.py:14-16  Cart.add") < out.index("tests/test_shop.py:1-2  add")
    assert search(project, "pay").startswith("2 definitions of pay:")


def test_nothing_found(project):
    assert search(project, "nope").startswith("No definition of nope")
    assert "is not a Python name" in search(project, "two words")
    assert "Could not parse: a_broken.py" in search(project, "broken")


def test_long_results_are_cut(project):
    (project / "big.py").write_text("def big():\n" + "    x = 1\n" * 5000)
    out = search(project, "big")
    assert len(out) < MAX_CHARS + 200
    assert "the definition ends at line 5001" in out


def test_links_out_of_the_project_are_skipped(project, tmp_path):
    (tmp_path / "outside.py").write_text("def secret():\n    pass\n")
    (project / "link.py").symlink_to(tmp_path / "outside.py")
    assert search(project, "secret").startswith("No definition")


def test_agent_uses_the_server(project):
    client = FakeClient(
        reply(find("a", name="Cart.total"), call("b", "read_file", path="shop.py"), stop="tool_use"),
        reply(find("c", wrong="x"), stop="tool_use"),
        reply(text("Done.")),
    )
    with McpTools(str(project)) as mcp:
        run = run_agent(client, "fake-model", "Hi", str(project), mcp=mcp)
    assert run.stop == "done" and mcp.calls == 2
    assert "find_symbol" in [t["name"] for t in client.requests[0]["tools"]]
    first = tool_results(run.messages[2])
    assert "shop.py:9-12" in result_text(first["a"]) and "LIMIT = 10" in result_text(first["b"])
    assert tool_results(run.messages[4])["c"]["is_error"]


def test_the_server_sees_edits(project):
    with McpTools(str(project)) as mcp:
        assert mcp.call("find_symbol", {"name": "fresh"})[0].startswith("No definition")
        (project / "new.py").write_text("def fresh():\n    pass\n")
        assert "new.py:1-2" in mcp.call("find_symbol", {"name": "fresh"})[0]


def test_harness(tmp_path):
    def client(use):
        first = find("a", name="x") if use else call("a", "list_files", path=".")
        return FakeClient(
            reply(first, stop="tool_use"),
            reply(call("b", "write_file", path="new.txt", content="x"), stop="tool_use"),
            reply(text("Done.")),
        )
    for use in (True, False):
        row = run_task(TASKS / "csv-nicknames", client(use), "fake-model", tmp_path, use_mcp=use)
        assert row["first_edit"] == 2 and row.get("mcp_calls") == (1 if use else None)
        json.dumps(row)
        print_summary([row])
