"""A stand-in for the Claude client that replays scripted replies, so checks are free and always the same."""
import copy
from types import SimpleNamespace as NS

from anthropic.types import Message


def text(t):
    return {"type": "text", "text": t}


def thinking():
    return {"type": "thinking", "thinking": "", "signature": "sig-must-come-back-unchanged"}


def call(id, name, **tool_input):
    return {"type": "tool_use", "id": id, "name": name, "input": tool_input}


def reply(*blocks, stop="end_turn", tokens=(100, 10)):
    return Message.model_validate({
        "id": "msg_fake", "type": "message", "role": "assistant", "model": "fake-model", "content": list(blocks),
        "stop_reason": stop, "stop_sequence": None,
        "usage": {"input_tokens": tokens[0], "output_tokens": tokens[1],
                  "cache_creation_input_tokens": 3, "cache_read_input_tokens": 7},
    })


class FakeClient:
    """`script` is a list of replies (or exceptions to raise). `requests` records what your loop sent."""

    def __init__(self, *script, repeat_last=False):
        self.script, self.repeat_last, self.requests = list(script), repeat_last, []
        self.messages = NS(create=self._create)

    def _create(self, **kwargs):
        self.requests.append(copy.deepcopy(kwargs))
        assert self.script, "your loop called the API again after the model had finished"
        r = self.script[0] if self.repeat_last and len(self.script) == 1 else self.script.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def plain(message):
    """A message as plain dicts, whether you stored SDK objects or dicts."""
    content = message["content"]
    if isinstance(content, str):
        content = [text(content)]
    return [b if isinstance(b, dict) else b.model_dump(exclude_none=True) for b in content]


def tool_results(message):
    assert message["role"] == "user", "tool results go back in a user message"
    return {b["tool_use_id"]: b for b in plain(message) if b["type"] == "tool_result"}


def result_text(block):
    c = block.get("content", "")
    return c if isinstance(c, str) else "".join(b.get("text", "") for b in c)
