"""Milestone 2: writing, editing, running commands.   uv run pytest checks/test_m2_tools.py -x"""
import time

import pytest

from agent.tools import TOOLS, run_tool


def ok(name, root, **tool_input):
    out, is_error = run_tool(name, tool_input, str(root))
    assert not is_error, out
    return out


def bad(name, root, **tool_input):
    out, is_error = run_tool(name, tool_input, str(root))
    assert is_error and out, f"expected an error, got: {out!r}"
    return out


def test_all_tools_are_offered():
    assert {"read_file", "list_files", "write_file", "edit_file", "run_command"} <= {t["name"] for t in TOOLS}


def test_write_creates_folders(root):
    ok("write_file", root, path="a/b/c.py", content="x = 1\n")
    assert (root / "a/b/c.py").read_text() == "x = 1\n"


def test_edit_replaces_one_place(root):
    ok("write_file", root, path="f.py", content="a = 1\nb = 1\n")
    ok("edit_file", root, path="f.py", old="b = 1", new="b = 2")
    assert (root / "f.py").read_text() == "a = 1\nb = 2\n"


def test_edit_refuses_to_guess(root):
    ok("write_file", root, path="f.py", content="x = 1\nx = 1\n")
    bad("edit_file", root, path="f.py", old="x = 1", new="x = 2")
    bad("edit_file", root, path="f.py", old="not there", new="x = 2")
    bad("edit_file", root, path="f.py", old="", new="x = 2")
    assert (root / "f.py").read_text() == "x = 1\nx = 1\n"


@pytest.mark.parametrize("path", ["../secret.txt", "a/../../secret.txt", "ABSOLUTE", "link/secret.txt"])
def test_cannot_leave_the_folder(root, path):
    (root / "link").symlink_to(root.parent)
    if path == "ABSOLUTE":
        path = str(root.parent / "secret.txt")
    assert "outside the workspace" not in bad("read_file", root, path=path)
    bad("write_file", root, path=path, content="overwritten")
    bad("edit_file", root, path=path, old="outside", new="inside")
    assert (root.parent / "secret.txt").read_text() == "outside the workspace"


def test_sibling_folder_with_same_prefix(root):
    (root.parent / "work-2").mkdir()
    (root.parent / "work-2" / "f.txt").write_text("other task")
    bad("read_file", root, path="../work-2/f.txt")


def test_command_output_and_exit_code(root):
    assert "hello from the file" in ok("run_command", root, command="cat hello.txt")
    # A failing command is information, not a broken tool: the model needs both the output and the exit code.
    out, _ = run_tool("run_command", {"command": "echo to-stderr >&2; exit 3"}, str(root))
    assert "to-stderr" in out and "3" in out


def test_silent_command_says_something(root):
    assert ok("run_command", root, command="true").strip()


def test_long_output_is_shortened(root):
    out = ok("run_command", root, command="echo FIRST; yes filler | head -n 200000; echo LAST")
    assert len(out) < 40_000
    assert "FIRST" in out and "LAST" in out, "keep both ends: the error is often on the last lines"


def test_long_file_is_shortened(root):
    (root / "big.txt").write_text("line\n" * 200_000)
    assert len(ok("read_file", root, path="big.txt")) < 100_000


def test_binary_file_does_not_crash(root):
    (root / "img.png").write_bytes(b"\x89PNG\xff\xfe\x00")
    run_tool("read_file", {"path": "img.png"}, str(root))


def test_hanging_command_is_stopped(root, monkeypatch):
    # Your tool passes a timeout to sandbox.run. This check shortens it.
    from agent import sandbox
    real = sandbox.run
    monkeypatch.setattr(sandbox, "run", lambda command, root, timeout=30: real(command, root, 1))
    start = time.time()
    out, _ = run_tool("run_command", {"command": "sleep 60"}, str(root))
    assert time.time() - start < 10 and "timed out" in out
