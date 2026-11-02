# agents.d — agents without code

Drop a `.json` (or `.yaml` with `pip install pyyaml`) file here and it becomes an agent on the next start.

```json
{
  "key": "pricing_analyst",            // unique id (can't reuse a built-in)
  "name": "Pricing Analyst",
  "room": "office",                     // office | lobby
  "role": "What this agent does.",
  "model": "gpt-4.1",
  "tools": ["search_web", "write_file"],  // any core or plugin tool — see: python run.py tools
  "instructions": "Extra rules for this agent.",
  "limits": { "searches_day": {"cap": 100, "period": "day"}, "spend_week": {"cap": 10, "period": "week"} }
}
```

Then: `python run.py agents` to check it loaded, and `python run.py ask pricing_analyst "..."` to run it.
