"""SDK for Python plugins.

    from office.sdk import tool, on

    @tool("word_count", "Count words in a text", {"text": {"type": "string"}})
    def word_count(args, api):
        return {"words": len(args["text"].split())}

    @on("deal.won")
    def celebrate(payload, api):
        api.notify_owner(f"Won {payload['name']}!")

'api' is a PluginAPI limited to the permissions in your plugin.json."""


def tool(name: str, description: str, properties: dict | None = None, required: list | None = None,
         counts_as: str | None = None, cost_usd: float | None = None, agents: list | None = None):
    """counts_as: a limit kind (e.g. 'searches_day') charged on each call for limited agents.
    cost_usd: dollars charged to the calling agent's spend limits on each call.
    agents: built-in agents that get this tool automatically while the plugin is enabled."""
    props = properties or {}

    def deco(fn):
        fn._office_tool = {"name": name, "description": description,
                           "parameters": {"type": "object", "properties": props,
                                          "required": required if required is not None else list(props)},
                           "counts_as": counts_as, "cost_usd": cost_usd, "agents": agents or []}
        return fn
    return deco


def on(*events: str):
    def deco(fn):
        fn._office_events = list(getattr(fn, "_office_events", [])) + list(events)
        return fn
    return deco
