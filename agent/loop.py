"""Milestone 1: the agent loop. You write run_agent."""
from dataclasses import dataclass, field
from agent.tools import TOOLS, run_tool

SYSTEM = "You are a coding agent. Fix the problem the user describes by reading and editing files in the current folder."


@dataclass
class RunResult:
    stop: str  # "done", "max_steps", or the API's stop_reason if it ended any other way ("max_tokens", "refusal", ...)
    steps: int  # number of API calls made
    final_text: str
    messages: list = field(default_factory=list)  # the full conversation, for your transcripts
    usage: dict = field(default_factory=dict)  # summed over all calls, with the keys below
    calls: list = field(default_factory=list) 

    # usage keys: input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens


def run_agent(client, model: str, prompt: str, root: str, max_steps: int = 30) -> RunResult:
    """Call client.messages.create(...) in a loop until the model stops asking for tools."""
    messages = [{"role": "user", "content": prompt}]
    usage = {"input_tokens": 0, "output_tokens": 0,
             "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
    final_text = ""
    calls = []

    for step in range(1, max_steps + 1):
        response = client.messages.create(
            model=model, max_tokens=32000, timeout=900, system=SYSTEM,
            tools=TOOLS, cache_control={"type": "ephemeral"}, messages=messages,
        )
        call = {key: getattr(response.usage, key) or 0 for key in usage}
        calls.append(call)
        for key in usage:
            usage[key] += call[key]

        messages.append({"role": "assistant", "content": response.content})
        final_text = "".join(b.text for b in response.content if b.type == "text")

        if response.stop_reason != "tool_use":
            stop = "done" if response.stop_reason == "end_turn" else response.stop_reason
            return RunResult(stop=stop, steps=step, final_text=final_text,
                             messages=messages, usage=usage, calls=calls)

        tool_results = []  # a new list every step
        for block in response.content:
            if block.type == "tool_use":
                result_text, is_error = run_tool(block.name, block.input, root)
                tool_results.append({"type": "tool_result", "tool_use_id": block.id,
                                     "content": result_text, "is_error": is_error})
        messages.append({"role": "user", "content": tool_results})

    return RunResult(stop="max_steps", steps=max_steps, final_text=final_text,
                     messages=messages, usage=usage, calls=calls)