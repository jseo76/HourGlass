"""Responses-API-shaped clients for The Office's supported model providers.

AgentRunner deliberately speaks one small Responses-like interface so its tool loop, limits,
and safety prompt stay provider-independent.  HTTP providers use urllib from the standard
library; secrets come only from environment variables and are never logged.
"""
import json
import os
import uuid
from dataclasses import dataclass
from urllib.parse import urlencode
from urllib.request import Request, urlopen


@dataclass
class Usage:
    input_tokens: int
    output_tokens: int


@dataclass
class FunctionCall:
    call_id: str
    name: str
    arguments: str
    type: str = "function_call"


@dataclass
class Response:
    id: str
    output: list
    output_text: str
    usage: Usage


def _post_json(url: str, headers: dict, payload: dict) -> dict:
    request = Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json", **headers}, method="POST")
    with urlopen(request, timeout=float(os.getenv("MODEL_HTTP_TIMEOUT", "120"))) as response:
        return json.loads(response.read())


def _endpoint(base: str, path: str) -> str:
    base = base.rstrip("/")
    return base if base.endswith(path) else base + path


class _ChatResponses:
    """Translate AgentRunner's Responses calls to OpenAI-compatible Chat Completions."""

    def __init__(self, base_url: str, api_key: str, headers=None, query=None, transport=None):
        self._url = _endpoint(base_url, "/chat/completions")
        if query:
            self._url += ("&" if "?" in self._url else "?") + urlencode(query)
        self._headers = {"Authorization": f"Bearer {api_key}", **(headers or {})}
        self._transport = transport or _post_json
        self._sessions = {}

    @staticmethod
    def _tools(schemas):
        return [{"type": "function", "function": {
            "name": schema["name"],
            "description": schema["description"],
            "parameters": schema["parameters"],
        }} for schema in schemas or []]

    def create(self, model=None, instructions=None, input=None, tools=None, previous_response_id=None, **_):
        messages = list(self._sessions.get(previous_response_id, []))
        if not messages and instructions:
            messages.append({"role": "system", "content": instructions})
        if isinstance(input, str):
            messages.append({"role": "user", "content": input})
        else:
            messages.extend({"role": "tool", "tool_call_id": item["call_id"], "content": item["output"]} for item in (input or []))
        payload = {"model": model, "messages": messages}
        chat_tools = self._tools(tools)
        if chat_tools:
            payload["tools"] = chat_tools
        data = self._transport(self._url, self._headers, payload)
        message = data["choices"][0]["message"]
        saved = dict(message)
        saved.setdefault("role", "assistant")
        messages.append(saved)
        response_id = data.get("id") or str(uuid.uuid4())
        self._sessions[response_id] = messages
        calls = [FunctionCall(call_id=call.get("id") or str(uuid.uuid4()), name=call["function"]["name"],
                              arguments=call["function"].get("arguments") or "{}")
                 for call in message.get("tool_calls", [])]
        usage = data.get("usage") or {}
        text = message.get("content") or ""
        if isinstance(text, list):
            text = "".join(part.get("text", "") for part in text if part.get("type") == "text")
        return Response(response_id, calls, text, Usage(usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0)))


class OpenAICompatibleClient:
    def __init__(self, base_url: str, api_key: str, headers=None, query=None, transport=None):
        self.responses = _ChatResponses(base_url, api_key, headers=headers, query=query, transport=transport)


class _GeminiResponses:
    def __init__(self, api_key: str, base_url: str, transport=None):
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._transport = transport or _post_json
        self._sessions = {}

    @staticmethod
    def _tools(schemas):
        declarations = []
        for schema in schemas or []:
            parameters = json.loads(json.dumps(schema["parameters"]))
            parameters.pop("additionalProperties", None)
            declarations.append({"name": schema["name"], "description": schema["description"], "parameters": parameters})
        return [{"functionDeclarations": declarations}] if declarations else None

    def create(self, model=None, instructions=None, input=None, tools=None, previous_response_id=None, **_):
        contents = list(self._sessions.get(previous_response_id, []))
        if isinstance(input, str):
            contents.append({"role": "user", "parts": [{"text": input}]})
        else:
            parts = [{"functionResponse": {"name": item.get("name", "tool"),
                                            "response": {"output": item["output"]}}} for item in (input or [])]
            contents.append({"role": "user", "parts": parts})
        payload = {"contents": contents}
        if instructions:
            payload["systemInstruction"] = {"parts": [{"text": instructions}]}
        gemini_tools = self._tools(tools)
        if gemini_tools:
            payload["tools"] = gemini_tools
        url = f"{self._base_url}/models/{model}:generateContent"
        data = self._transport(url, {"x-goog-api-key": self._api_key}, payload)
        content = data["candidates"][0]["content"]
        contents.append(content)
        response_id = str(uuid.uuid4())
        self._sessions[response_id] = contents
        calls, text = [], []
        for part in content.get("parts", []):
            if "text" in part:
                text.append(part["text"])
            if "functionCall" in part:
                call = part["functionCall"]
                call_id = call.get("id") or str(uuid.uuid4())
                calls.append(FunctionCall(call_id, call["name"], json.dumps(call.get("args") or {})))
        usage = data.get("usageMetadata") or {}
        return Response(response_id, calls, "".join(text),
                        Usage(usage.get("promptTokenCount", 0), usage.get("candidatesTokenCount", 0)))


class GeminiClient:
    def __init__(self, api_key: str, base_url=None, transport=None):
        self.responses = _GeminiResponses(api_key, base_url or os.getenv("GEMINI_ENDPOINT", "https://generativelanguage.googleapis.com/v1beta"), transport)


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is required for the selected model provider")
    return value


def provider_for(agent_key: str, model: str, room_override: str | None = None) -> str:
    alias = "CODER" if agent_key == "product_builder" else agent_key.upper()
    # Room-level override takes highest precedence
    if room_override:
        return room_override.strip().lower()
    explicit = os.getenv(f"PROVIDER_{alias}") or os.getenv(f"PROVIDER_{agent_key.upper()}") or os.getenv("OFFICE_PROVIDER")
    if explicit:
        return explicit.strip().lower()
    if model.lower().startswith("claude") and os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic"
    if os.getenv("FOUNDRY_ENDPOINT") and os.getenv("FOUNDRY_API_KEY") and os.getenv(f"MODEL_{alias}"):
        return "foundry"
    return "openai"


def create_model_client(provider: str, model: str):
    provider = provider.lower()
    if provider == "openai":
        from openai import OpenAI
        return OpenAI(api_key=_required("OPENAI_API_KEY"))
    if provider == "anthropic":
        from .anthropic_responses import AnthropicResponsesClient
        return AnthropicResponsesClient(api_key=_required("ANTHROPIC_API_KEY"))
    if provider == "foundry":
        endpoint = _required("FOUNDRY_ENDPOINT")
        key = _required("FOUNDRY_API_KEY")
        query = {"api-version": os.getenv("FOUNDRY_API_VERSION")} if os.getenv("FOUNDRY_API_VERSION") else None
        if os.getenv("FOUNDRY_API_STYLE", "responses").lower() == "chat":
            return OpenAICompatibleClient(endpoint, key, headers={"api-key": key}, query=query)
        # The gpt-6.1 deployments reject function tools on /chat/completions (they reason by default), so talk
        # to the Responses API like the plain OpenAI provider does. FOUNDRY_API_STYLE=chat restores the old path.
        from openai import OpenAI
        return OpenAI(base_url=endpoint, api_key=key, default_headers={"api-key": key}, default_query=query)
    if provider == "openrouter":
        if not model.lower().endswith(":free"):
            raise ValueError("OpenRouter is restricted to model ids ending in ':free'")
        headers = {}
        if os.getenv("OPENROUTER_SITE_URL"):
            headers["HTTP-Referer"] = os.getenv("OPENROUTER_SITE_URL")
        if os.getenv("OPENROUTER_APP_NAME"):
            headers["X-Title"] = os.getenv("OPENROUTER_APP_NAME")
        return OpenAICompatibleClient(os.getenv("OPENROUTER_ENDPOINT", "https://openrouter.ai/api/v1"), _required("OPENROUTER_API_KEY"), headers=headers)
    if provider == "deepseek":
        return OpenAICompatibleClient(os.getenv("DEEPSEEK_ENDPOINT", "https://api.deepseek.com"), _required("DEEPSEEK_API_KEY"))
    if provider in ("xai", "grok"):
        return OpenAICompatibleClient(os.getenv("XAI_ENDPOINT", "https://api.x.ai/v1"), _required("XAI_API_KEY"))
    if provider in ("google", "gemini"):
        return GeminiClient(_required("GEMINI_API_KEY"))
    raise ValueError(f"Unsupported model provider '{provider}'")
