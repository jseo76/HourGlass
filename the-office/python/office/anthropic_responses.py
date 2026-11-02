"""Adapter so a Claude model can be used anywhere agents.py expects an OpenAI Responses-API client.

AgentRunner.run() is written against OpenAI's stateful Responses API (previous_response_id chaining,
resp.output / resp.output_text / resp.usage.input_tokens). Anthropic's own OpenAI-SDK compatibility
layer only covers Chat Completions, not Responses, so a base_url swap (like the Foundry one above it
in agents.py) doesn't work for Claude — this translates calls to Anthropic's native Messages API instead.
Conversation history is kept in memory keyed by a response id, since Anthropic has no previous_response_id."""
import json
import os
import uuid
from dataclasses import dataclass


@dataclass
class _Usage:
    input_tokens: int
    output_tokens: int


@dataclass
class _FunctionCall:
    call_id: str
    name: str
    arguments: str
    type: str = "function_call"


@dataclass
class _Response:
    id: str
    output: list
    output_text: str
    usage: _Usage


def _to_anthropic_tools(schemas: list) -> list:
    return [{"name": s["name"], "description": s["description"], "input_schema": s["parameters"]} for s in schemas]


class _Responses:
    def __init__(self, client, max_tokens):
        self._client = client
        self._max_tokens = max_tokens
        self._sessions: dict[str, list] = {}

    def create(self, model=None, instructions=None, input=None, tools=None, previous_response_id=None, **_):
        messages = list(self._sessions.get(previous_response_id, []))
        if isinstance(input, str):
            messages.append({"role": "user", "content": input})
        else:  # list of {"type": "function_call_output", "call_id": ..., "output": ...} from AgentRunner.run()
            messages.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": o["call_id"], "content": o["output"]} for o in input]})
        resp = self._client.messages.create(
            model=model, system=instructions or "", max_tokens=self._max_tokens,
            messages=messages, tools=_to_anthropic_tools(tools or []) or None)
        assistant_content, calls, text = [], [], []
        for block in resp.content:
            if block.type == "text":
                assistant_content.append({"type": "text", "text": block.text})
                text.append(block.text)
            elif block.type == "tool_use":
                assistant_content.append({"type": "tool_use", "id": block.id, "name": block.name, "input": block.input})
                calls.append(_FunctionCall(call_id=block.id, name=block.name, arguments=json.dumps(block.input)))
        messages.append({"role": "assistant", "content": assistant_content})
        new_id = str(uuid.uuid4())
        self._sessions[new_id] = messages
        return _Response(id=new_id, output=calls, output_text="".join(text),
                          usage=_Usage(resp.usage.input_tokens, resp.usage.output_tokens))


class AnthropicResponsesClient:
    """Drop-in for openai.OpenAI() — pass as AgentRunner(key, client=AnthropicResponsesClient())."""

    def __init__(self, api_key: str | None = None):
        import anthropic  # pip install anthropic
        self._client = anthropic.Anthropic(api_key=api_key)
        max_tokens = int(os.getenv("ANTHROPIC_MAX_TOKENS", "8192"))
        self.responses = _Responses(self._client, max_tokens)
