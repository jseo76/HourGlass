# Lead sources: Google Places + Apollo

Gives your **Customer Finder** real lead data. Nothing is sent to anyone. These are lookups only.

| Tool | Source | Cost |
|---|---|---|
| `find_local_businesses` | Google Maps: name, website, phone, rating | Google's monthly free allowance, then a few cents per search |
| `site_contacts` | The business's own website: emails, socials, outdated-site signs | Free |
| `apollo_find_people` | Apollo: owners/managers at companies | Free to search |
| `apollo_get_email` | Apollo: reveals one work email | 1 Apollo credit |

## Turn it on (about 10 minutes)

**Google Places key**
1. console.cloud.google.com → create a project → **APIs & Services → Library** → enable **Places API (New)**.
2. **Credentials → Create credentials → API key**. Click the key → **API restrictions** → restrict to *Places API (New)*.
3. **Billing** must be on (Google requires it, even inside the free allowance). Set a **budget alert** at $10.

**Apollo key**
1. apollo.io → **Settings → Integrations → API** → **Create new key**. Tick the search and enrichment endpoints. Enable **Set as master key** if Apollo offers it.
2. API access depends on your Apollo plan. If you get an error saying "403" or "not accessible with this api_key", the free plan doesn't include it. Use Apollo in your browser instead, and keep Google Places here.

**Then, on agenthq:**
```bash
nano ~/AgentHQ/the-office-kit/python/.env
#   GOOGLE_PLACES_API_KEY=...
#   APOLLO_API_KEY=...
#   ADAPTER_SEARCH=lead-sources      # makes search_web use Google Places too
cd ~/AgentHQ/the-office-kit/python && source .venv/bin/activate
python run.py plugin-enable lead-sources
sudo systemctl restart office
```

## Try it
Give Customer Finder a goal like:
> Find 20 nail salons and med spas in Austin TX with no website or an outdated one. Check each site, find the owner's email, and save the 70+ ones.

Leads land in your morning approval queue. Closer drafts the emails, and nothing is sent until you approve and `DRY_RUN=0`.

**Daily cap:** every lookup counts toward Customer Finder's `searches_day` limit (500 by default). Lower it in The Office → Limits to control cost.
