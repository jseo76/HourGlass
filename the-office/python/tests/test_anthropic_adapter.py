"""Offline tests for the Responses-API-shaped adapter in front of Anthropic's Messages API.
No network and no real anthropic.Anthropic() client — a fake stands in for it."""
import copy
import json
from dataclasses import dataclass

from office.anthropic_responses import _Responses, _to_anthropic_tools


@dataclass
class _Block:
    type: str
    text: str = ""
    id: str = ""
    name: str = ""
    input: dict | None = None


@dataclass
class _Usage:
    input_tokens: int
    output_tokens: int


class _FakeResp:
    def __init__(self, content, usage):
        self.content = content
        self.usage = usage


class _FakeMessages:
    def __init__(self, replies):
        self._replies = list(replies)
        self.calls = []

    def create(self, **kw):
        self.calls.append(copy.deepcopy(kw))  # snapshot now: the adapter mutates its `messages` list after this returns
        return self._replies.pop(0)


class _FakeClient:
    def __init__(self, replies):
        self.messages = _FakeMessages(replies)


TOOL_SCHEMA = {"type": "function", "name": "save_lead", "description": "save a lead",
               "parameters": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]},
               "strict": True}


def test_to_anthropic_tools_drops_the_openai_specific_keys():
    out = _to_anthropic_tools([TOOL_SCHEMA])
    assert out == [{"name": "save_lead", "description": "save a lead", "input_schema": TOOL_SCHEMA["parameters"]}]


def test_first_call_starts_a_conversation_and_returns_a_function_call():
    client = _FakeClient([_FakeResp([_Block("tool_use", id="call1", name="save_lead", input={"name": "Acme"})],
                                     _Usage(10, 5))])
    r = _Responses(client, max_tokens=1234)
    resp = r.create(model="claude-sonnet-5", instructions="be nice", input="find leads", tools=[TOOL_SCHEMA])

    kw = client.messages.calls[0]
    assert kw["model"] == "claude-sonnet-5" and kw["system"] == "be nice" and kw["max_tokens"] == 1234
    assert kw["messages"] == [{"role": "user", "content": "find leads"}]
    assert kw["tools"] == _to_anthropic_tools([TOOL_SCHEMA])

    assert resp.output_text == ""
    assert resp.usage.input_tokens == 10 and resp.usage.output_tokens == 5
    [call] = resp.output
    assert call.type == "function_call" and call.call_id == "call1" and call.name == "save_lead"
    assert json.loads(call.arguments) == {"name": "Acme"}


def test_second_call_resumes_history_via_previous_response_id_and_sends_tool_result():
    client = _FakeClient([
        _FakeResp([_Block("tool_use", id="call1", name="save_lead", input={"name": "Acme"})], _Usage(10, 5)),
        _FakeResp([_Block("text", text="Done!")], _Usage(20, 3)),
    ])
    r = _Responses(client, max_tokens=1234)
    first = r.create(model="claude-sonnet-5", instructions="be nice", input="find leads", tools=[TOOL_SCHEMA])

    second = r.create(model="claude-sonnet-5", instructions="be nice", tools=[TOOL_SCHEMA],
                       previous_response_id=first.id,
                       input=[{"type": "function_call_output", "call_id": "call1", "output": "ok"}])

    messages = client.messages.calls[1]["messages"]
    assert messages[0] == {"role": "user", "content": "find leads"}
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"][0] == {"type": "tool_use", "id": "call1", "name": "save_lead", "input": {"name": "Acme"}}
    assert messages[2] == {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "call1", "content": "ok"}]}

    assert second.output == []
    assert second.output_text == "Done!"
