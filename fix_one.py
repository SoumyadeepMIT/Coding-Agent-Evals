import json
import shutil
import tempfile
from pathlib import Path

import anthropic
from agent.loop import run_agent

task = Path("tasks/bill-split-cents")
work = Path(tempfile.mkdtemp()) / "repo"
shutil.copytree(task / "repo", work)   # work on a copy, never the original

prompt = json.loads((task / "task.json").read_text())["prompt"]
result = run_agent(anthropic.Anthropic(), "claude-haiku-5-5", prompt, str(work))

for message in result.messages:        # show each tool the agent used
    if message["role"] == "assistant":
        for block in message["content"]:
            if block.type == "tool_use":
                print("->", block.name, str(block.input)[:150])

print("\n" + result.final_text)
print(result.stop, result.steps, result.usage)
print("\n--- bill/split.py now ---\n" + (work / "bill/split.py").read_text())