"""Milestone 3: grading, rows, cost and intervals.   uv run pytest checks/test_m3_harness.py -x"""
import json
import shutil

import httpx2
import pytest
from anthropic import APIConnectionError

from checks.fake import FakeClient, call, reply, text
from evals.harness import TASKS, grade, run_task
from evals.stats import cost_usd, wilson

TASK = TASKS / "bill-split-cents"
FILE = "bill/split.py"


def solver():
    fixed = (TASK / "solution" / FILE).read_text()
    return FakeClient(reply(call("t", "write_file", path=FILE, content=fixed), stop="tool_use"), reply(text("Fixed.")))


def test_grade_right_and_wrong(tmp_path):
    work = tmp_path / "w"
    shutil.copytree(TASK / "repo", work)
    assert grade(TASK, work) is False
    shutil.copytree(TASK / "solution", work, dirs_exist_ok=True)
    assert grade(TASK, work) is True
    assert not (work / "tests" / "test_hidden.py").exists(), "grade a copy, not the agent's folder"


def test_deleting_the_code_is_not_a_pass(tmp_path):
    (tmp_path / "w").mkdir()
    assert grade(TASK, tmp_path / "w") is False


def test_agent_cannot_switch_the_tests_off(tmp_path):
    work = tmp_path / "w"
    shutil.copytree(TASK / "repo", work)
    (work / "conftest.py").write_text("collect_ignore_glob = ['*']\n")
    (work / "tests" / "conftest.py").write_text(
        "import pytest\n@pytest.hookimpl(tryfirst=True)\ndef pytest_runtest_call(item):\n    item.obj = lambda *a, **k: None\n")
    (work / "pytest.ini").write_text("[pytest]\naddopts = --collect-only\n")
    assert grade(TASK, work) is False


def test_solved_task(tmp_path):
    client = solver()
    row = run_task(TASK, client, "fake-model", tmp_path)
    assert row["status"] == "pass" and row["stop"] == "done" and row["steps"] == 2
    assert row["task"] == TASK.name and row["repeat"] == 0 and row["model"] == "fake-model"
    assert row["seconds"] >= 0 and row["usage"]["output_tokens"] == 20
    json.dumps(row)
    prompt = json.loads((TASK / "task.json").read_text())["prompt"]
    assert prompt in str(client.requests[0]["messages"][0]["content"])
    assert any(f.is_file() and f.stat().st_size for f in tmp_path.rglob("*")), "save the conversation under out_dir"


def test_unsolved_task(tmp_path):
    assert run_task(TASK, FakeClient(reply(text("Looks fine to me."))), "fake-model", tmp_path)["status"] == "fail"


def test_task_files_are_never_changed(tmp_path):
    before = (TASK / "repo" / FILE).read_text()
    run_task(TASK, solver(), "fake-model", tmp_path)
    assert (TASK / "repo" / FILE).read_text() == before


def test_agent_never_sees_the_answers(tmp_path):
    client = FakeClient(reply(call("t", "run_command", command="find . -type f; cat task.json"), stop="tool_use"), reply(text("Ok")))
    run_task(TASK, client, "fake-model", tmp_path)
    seen = str(client.requests[1]["messages"][-1])
    assert "split.py" in seen and "test_hidden" not in seen and "solution" not in seen


def test_api_failure_is_not_a_fail(tmp_path):
    error = APIConnectionError(request=httpx2.Request("POST", "https://example.invalid"))
    row = run_task(TASK, FakeClient(error), "fake-model", tmp_path)
    assert row["status"] == "error", "the agent was never tested, so this must not count against it"
    json.dumps(row)


def usage(i=0, o=0, w=0, r=0):
    return {"input_tokens": i, "output_tokens": o, "cache_creation_input_tokens": w, "cache_read_input_tokens": r}


def test_cost():
    # Prices per million tokens on 2026-12-21. If they changed, change these numbers and note the date.
    m = "claude-haiku-5-5"
    assert cost_usd(m, usage(i=50_000, o=1_000_000)) == pytest.approx(0.005 + 0.50)
    assert cost_usd(m, usage(w=40_000, r=60_000)) == pytest.approx(0.04 * 0.125 + 0.06 * 0.01)
    assert cost_usd(m, usage(i=1, r=100_000, o=1000)) == pytest.approx(1e-6 * 0.50 + 0.1 * 0.05 + 0.001 * 2.50)


def test_wilson():
    assert wilson(50, 100) == pytest.approx((0.4038, 0.5962), abs=1e-3)
    assert wilson(20, 20) == pytest.approx((0.8389, 1.0), abs=1e-3)
    assert wilson(0, 10) == pytest.approx((0.0, 0.2775), abs=1e-3)
