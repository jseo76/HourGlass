"""Mocked provider tests: no network calls and no real secret values."""
import copy
import json

import pytest

from office.model_clients import GeminiClient, OpenAICompatibleClient, create_model_client, provider_for


TOOL = {"type": "function", "name": "lookup", "description": "Look up a record",
        "parameters": {"type": "object", "properties": {"id": {"type": "string"}},
                       "required": ["id"], "additionalProperties": False}, "strict": True}


class Recorder:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def __call__(self, url, headers, payload):
        self.calls.append((url, copy.deepcopy(headers), copy.deepcopy(payload)))
        return self.replies.pop(0)


def chat_reply(tool=False):
    message = ({"role": "assistant", "content": None, "tool_calls": [
        {"id": "call-1", "type": "function", "function": {"name": "lookup", "arguments": "{\"id\":\"7\"}"}}
    ]} if tool else {"role": "assistant", "content": "done"})
    return {"id": "response-1", "choices": [{"message": message}],
            "usage": {"prompt_tokens": 4, "completion_tokens": 2}}


@pytest.mark.parametrize("provider,key_var,endpoint_var,default_endpoint", [
    ("deepseek", "DEEPSEEK_API_KEY", "DEEPSEEK_ENDPOINT", "https://api.deepseek.com"),
    ("xai", "XAI_API_KEY", "XAI_ENDPOINT", "https://api.x.ai/v1"),
])
def test_openai_compatible_provider_factories(monkeypatch, provider, key_var, endpoint_var, default_endpoint):
    monkeypatch.setenv(key_var, "test-key")
    monkeypatch.delenv(endpoint_var, raising=False)
    client = create_model_client(provider, "provider-model")
    assert client.responses._url == default_endpoint + "/chat/completions"
    assert client.responses._headers["Authorization"] == "Bearer test-key"


def test_foundry_factory_chat_style_uses_configured_endpoint_and_api_version(monkeypatch):
    monkeypatch.setenv("FOUNDRY_ENDPOINT", "https://example.invalid/openai/v1")
    monkeypatch.setenv("FOUNDRY_API_KEY", "test-key")
    monkeypatch.setenv("FOUNDRY_API_VERSION", "2026-01-01")
    monkeypatch.setenv("FOUNDRY_API_STYLE", "chat")
    client = create_model_client("foundry", "deployment")
    assert client.responses._url == "https://example.invalid/openai/v1/chat/completions?api-version=2026-01-01"
    assert client.responses._headers["api-key"] == "test-key"


def test_foundry_factory_defaults_to_the_responses_api(monkeypatch):
    monkeypatch.setenv("FOUNDRY_ENDPOINT", "https://example.invalid/openai/v1")
    monkeypatch.setenv("FOUNDRY_API_KEY", "test-key")
    monkeypatch.delenv("FOUNDRY_API_STYLE", raising=False)
    client = create_model_client("foundry", "deployment")
    assert str(client.base_url).startswith("https://example.invalid/openai/v1")
    assert client.responses is not None
    assert client.default_headers["api-key"] == "test-key"


def test_openrouter_factory_accepts_only_free_model_ids(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    with pytest.raises(ValueError, match="ending in ':free'"):
        create_model_client("openrouter", "vendor/paid-model")
    client = create_model_client("openrouter", "vendor/free-model:free")
    assert client.responses._url == "https://openrouter.ai/api/v1/chat/completions"


def test_chat_adapter_preserves_tool_calling_and_usage():
    recorder = Recorder([chat_reply(tool=True), chat_reply()])
    client = OpenAICompatibleClient("https://example.invalid/v1", "test-key", transport=recorder)
    first = client.responses.create(model="m", instructions="safe", input="start", tools=[TOOL])
    assert recorder.calls[0][2]["tools"][0] == {"type": "function", "function": {
        "name": "lookup", "description": "Look up a record", "parameters": TOOL["parameters"]}}
    assert first.output[0].name == "lookup" and json.loads(first.output[0].arguments) == {"id": "7"}
    assert (first.usage.input_tokens, first.usage.output_tokens) == (4, 2)
    second = client.responses.create(model="m", instructions="safe", previous_response_id=first.id,
                                     input=[{"call_id": "call-1", "name": "lookup", "output": "ok"}], tools=[TOOL])
    assert recorder.calls[1][2]["messages"][-1] == {"role": "tool", "tool_call_id": "call-1", "content": "ok"}
    assert second.output_text == "done"


def test_gemini_native_adapter_translates_tools_and_usage():
    recorder = Recorder([{"candidates": [{"content": {"role": "model", "parts": [
        {"functionCall": {"id": "g1", "name": "lookup", "args": {"id": "7"}}}
    ]}}], "usageMetadata": {"promptTokenCount": 3, "candidatesTokenCount": 1}}])
    client = GeminiClient("test-key", base_url="https://example.invalid/v1beta", transport=recorder)
    response = client.responses.create(model="gemini-test", instructions="safe", input="start", tools=[TOOL])
    url, headers, payload = recorder.calls[0]
    assert url.endswith("/models/gemini-test:generateContent") and headers == {"x-goog-api-key": "test-key"}
    assert payload["tools"][0]["functionDeclarations"][0]["name"] == "lookup"
    assert "additionalProperties" not in payload["tools"][0]["functionDeclarations"][0]["parameters"]
    assert response.output[0].name == "lookup" and response.usage.input_tokens == 3


def test_anthropic_factory_and_provider_override(monkeypatch):
    class FakeAnthropic:
        def __init__(self, api_key=None):
            self.api_key = api_key

    import anthropic
    monkeypatch.setattr(anthropic, "Anthropic", FakeAnthropic)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    assert create_model_client("anthropic", "claude-test").responses is not None
    monkeypatch.setenv("PROVIDER_CODER", "gemini")
    assert provider_for("product_builder", "anything") == "gemini"
