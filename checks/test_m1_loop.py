"""Milestone 1: the loop, with read_file and list_files.   uv run pytest checks/test_m1_loop.py -x"""
from agent.loop import run_agent
from agent.tools import TOOLS, run_tool
from checks.fake import FakeClient, call, plain, reply, result_text, text, thinking, tool_results


def go(client, root, **kw):
    return run_agent(client, "fake-model", "Say hi", str(root), **kw)


def test_answer_without_tools(root):
    client = FakeClient(reply(text("Hi!")))
    r = go(client, root)
    assert (r.stop, r.steps, r.final_text) == ("done", 1, "Hi!")
    sent = client.requests[0]
    assert sent["model"] == "fake-model" and sent["tools"] and sent["max_tokens"] >= 4096
    assert sent["messages"][0]["role"] == "user" and "Say hi" in str(sent["messages"][0]["content"])


def test_tool_result_goes_back(root):
    client = FakeClient(reply(call("t1", "read_file", path="hello.txt"), stop="tool_use"), reply(text("Done")))
    r = go(client, root)
    assert (r.stop, r.steps) == ("done", 2)
    results = tool_results(client.requests[1]["messages"][-1])
    assert "hello from the file" in result_text(results["t1"])


def test_whole_reply_is_kept(root):
    # Every block goes back exactly as it came, thinking included. Dropping one can make the API reject the next call.
    blocks = [thinking(), text("Let me look."), call("t1", "read_file", path="hello.txt")]
    client = FakeClient(reply(*blocks, stop="tool_use"), reply(text("Done")))
    go(client, root)
    assistant = client.requests[1]["messages"][-2]
    assert assistant["role"] == "assistant"
    got = [{k: b[k] for k in want} for b, want in zip(plain(assistant), blocks, strict=True)]
    assert got == blocks


def test_two_calls_in_one_reply(root):
    # Both results go back together, in ONE user message.
    client = FakeClient(
        reply(call("a", "read_file", path="hello.txt"), call("b", "list_files", path="."), stop="tool_use"),
        reply(text("Done")),
    )
    go(client, root)
    assert set(tool_results(client.requests[1]["messages"][-1])) == {"a", "b"}


def test_tool_mistakes_are_reported_not_raised(root):
    client = FakeClient(
        reply(call("a", "read_file", path="nope.txt"), call("b", "no_such_tool"), call("c", "read_file"), stop="tool_use"),
        reply(text("Done")),
    )
    r = go(client, root)
    results = tool_results(client.requests[1]["messages"][-1])
    assert r.stop == "done"
    for id in "abc":
        assert results[id].get("is_error") is True and result_text(results[id]), id


def test_step_limit(root):
    client = FakeClient(reply(call("t", "list_files", path="."), stop="tool_use"), repeat_last=True)
    r = go(client, root, max_steps=4)
    assert (r.stop, r.steps, len(client.requests)) == ("max_steps", 4, 4)


def test_cut_off_reply_runs_nothing(root):
    # A reply that hit max_tokens may hold half a tool call. Stop, and say why.
    client = FakeClient(reply(call("t", "read_file", path="hello.txt"), stop="max_tokens"))
    r = go(client, root)
    assert (r.stop, r.steps) == ("max_tokens", 1)


def test_usage_adds_up(root):
    client = FakeClient(
        reply(call("t", "list_files", path="."), stop="tool_use", tokens=(100, 10)), reply(text("Done"), tokens=(250, 20)),
    )
    u = go(client, root).usage
    assert (u["input_tokens"], u["output_tokens"]) == (350, 30)
    assert (u["cache_creation_input_tokens"], u["cache_read_input_tokens"]) == (6, 14)


def test_full_conversation_is_returned(root):
    client = FakeClient(reply(call("t", "list_files", path="."), stop="tool_use"), reply(text("Done")))
    assert [m["role"] for m in go(client, root).messages] == ["user", "assistant", "user", "assistant"]


def test_history_only_grows(root):
    # Never edit earlier messages between calls: it breaks prompt caching, and newer models can reject it.
    step = [reply(call(f"t{i}", "list_files", path="."), stop="tool_use") for i in range(3)]
    client = FakeClient(*step, reply(text("Done")))
    go(client, root)
    for before, after in zip(client.requests, client.requests[1:]):
        n = len(before["messages"])
        strip = lambda ms: [(m["role"], [{k: v for k, v in b.items() if k != "cache_control"} for b in plain(m)]) for m in ms]
        assert strip(after["messages"][:n]) == strip(before["messages"])


def test_tool_definitions():
    names = [t["name"] for t in TOOLS]
    assert {"read_file", "list_files"} <= set(names) and len(names) == len(set(names))
    for t in TOOLS:
        assert t["description"] and t["input_schema"]["type"] == "object", t["name"]


def test_list_files(root):
    (root / "pkg").mkdir()
    (root / "pkg" / "mod.py").write_text("")
    out, is_error = run_tool("list_files", {"path": "."}, str(root))
    assert not is_error and "hello.txt" in out and "pkg" in out
