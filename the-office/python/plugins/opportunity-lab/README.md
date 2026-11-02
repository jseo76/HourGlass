# Opportunity Lab

Agents research, build and sell **advanced AI and enterprise software**. Main goal: **Azure Marketplace**. Also AppSource/Teams/Copilot, AWS and Google Cloud Marketplace, Salesforce AppExchange, ServiceNow, Atlassian, SAP, VS Code/JetBrains, Slack/Zoom, Chrome/Edge enterprise extensions, Google Workspace and desktop apps. No websites, social media or consumer apps.

## The pipeline (a state machine; agents can't skip steps)
```
researched → reviewed → (YOU pick) → testing → approved_build → building → built → (YOU: listing live) → selling
        ↘ killed      ↘ killed       ↘ skip test ↗                                        ↘ paused / killed
```
1. **Scout researches all day** (`cli.py hourly`, every 2 hours by default). Every report needs:
   - 5+ dated sources from 3+ sites; **every quote is checked against the page text**
   - **2+ competitor prices from pricing pages opened in the last 14 days**, and the price must appear in the quote
   - the **current model/cloud price** used to estimate cost per customer
   - margin of 75%+; a price at or below competitors unless the moat justifies more
   - a dated reason it's urgent, a moat, the $10k math, and a demand test chosen for that product
    - nothing about websites, social media or consumer apps, and no duplicates
    - a **Proposal** that argues why the product should be built, gives a concrete marketing plan and customer-finding plan, and models expected monthly revenue, costs, gross profit, and margin
    - optionally, a Claude second opinion. Claude may challenge assumptions, identify missing research, or suggest experiments, but it is advisory only: it never replaces dated source URLs, page-verified quotes, current prices, or the owner pick.
2. **The Skeptic attacks every report** and kills it if it's already free or bundled, has cheaper competitors, weak or old evidence, or needs a sales team.
3. **Scores are calculated by code** (urgency, evidence, willingness to pay, competition, buildability, channel). Azure Marketplace scores highest.
4. **You pick** at `https://<office>:8443/ideas` (owner password): *Pick* (runs the demand test) or *Pick, skip test*.
5. **Demand test:** Coder publishes a pilot page with a signup form, and Seller invites matching companies and partners. Signups and replies are counted automatically. When the threshold is reached, it moves to the build.
6. **Coder builds one product a day.** Enterprise giants continue day after day with a PROGRESS.md. Each build includes tests, an eval set, a product page and a Stripe payment link.
7. **Seller:** writes marketplace listings (you submit them), contacts **partners and MSPs** (25% margin offer) and buyers with public signs of the problem, and drafts LinkedIn, Reddit and Tech Community posts (you publish them).
8. **The inbox is read daily.** Replies move deals forward, "interested" alerts you, and "stop" removes the address forever.
9. **Prices are re-checked daily.** If a competitor's price page changes, you're alerted.

## The $100k Azure Marketplace milestone
- **Products that count:** Microsoft-platform products count most: Office/Outlook add-ins, Teams apps, Copilot agents, SharePoint, Power Platform, Dynamics 365 and Fabric. Transactable offers (billed by Microsoft) score extra.
- **Record your sales:** each month, record revenue from Partner Center → Payouts with `cli.py sale <slug> <usd>`.
- **Track progress** on the /ideas page and in the daily digest. Change the goal with `AZURE_MILESTONE_USD`.

## Pricing rules the agents follow
- **Charge for value** (hours saved, risk avoided), never for tokens. AI costs keep falling; your price shouldn't.
- **Launch at or slightly below the median current competitor price**, unless the moat clearly justifies more.
- **Gross margin 75%+** after marketplace fees. Microsoft's SaaS fee has been about 3%; check Partner Center for the current fee.
- **2–3 plans:** Team (per user), Business, Enterprise (SSO, audit, admin; per tenant/site). A 14–30 day free trial, and annual billing with 2 months free.
- **Every price in a report cites its source and the date it was checked.**

## Proposal format

Every saved report must include this object. Keep the numbers internally consistent and state assumptions; do not present forecasts as facts.

```json
{
  "proposal": {
    "build_case": "Why this problem is urgent, valuable, defensible, and feasible now.",
    "marketing_plan": "The marketplace, partner, content, event, and/or paid-test motions, with a first 30-day sequence.",
    "customer_plan": "The exact buyer role, qualifying signal, public research route, outreach offer, and demand-test threshold.",
    "profit_model": {
      "customer_count": 8,
      "monthly_revenue": 16000,
      "monthly_costs": 3200,
      "monthly_gross_profit": 12800,
      "gross_margin_pct": 80,
      "assumptions": "8 customers at $2,000/month; model/cloud, support, marketplace, and acquisition costs itemized here."
    },
    "claude_review": "Optional second opinion; label uncertainty and disagreements."
  }
}
```

The profit model is a forecast, not a promise. Revenue should reconcile with the pricing plan and customer count; costs should include model/cloud usage, marketplace fees, support, and a reasonable acquisition allowance. The owner still decides whether to pick, skip the demand test, build, and list.

## Cron (set up by Claude Code)
```
0 */2 * * *  cd ~/AgentHQ/the-office-kit/python && .venv/bin/python plugins/opportunity-lab/cli.py hourly >> ~/opportunity.log 2>&1
30 1 * * *   cd ~/AgentHQ/the-office-kit/python && .venv/bin/python plugins/opportunity-lab/cli.py daily  >> ~/opportunity.log 2>&1
```
Cost: each research run is about $0.50–3 in model costs. Spend caps per agent are in the agent files and The Office → Limits.

## Keys (`.env`)
| Key | For |
|---|---|
| `BRAVE_API_KEY` or `TAVILY_API_KEY` | web search |
| `NETLIFY_AUTH_TOKEN` | product and pilot pages (turn on **Form detection** in the Netlify site settings once) |
| `STRIPE_SECRET_KEY` (restricted) | payment links |
| `INBOX_IMAP_HOST`, `INBOX_USER`, `INBOX_PASS` | reading replies (Google Workspace app password) |
| `SELLER_NAME`, `SELLER_ADDRESS` | the sender on every email (required by law) |
| `PARTNER_MARGIN_PCT` (25), `SELL_MAX_NEW_BUYERS_DAY` (30), `PRICE_MAX_AGE_DAYS` (14) | rules |

## Before emails go out (`DRY_RUN=0`)
1. **Separate domain:** use a sending domain separate from your main one (e.g. `getproductname.com`), with a Google Workspace mailbox.
2. **DNS records:** add SPF, DKIM and DMARC in the domain's DNS (Google Admin → Apps → Gmail → Authenticate email).
3. **Warm it up:** 10–20 normal emails a day for 2–3 weeks before outreach. Keep `SELL_MAX_NEW_BUYERS_DAY` at 30 or less.
4. **Turn on sending:** enable `smtp-email` with the same mailbox, then set `DRY_RUN=0`.

## What only you can do
Partner Center (Azure Marketplace/AppSource), AWS Marketplace seller account, Google Cloud Marketplace partner account, Chrome Web Store developer account, and Stripe. These all need your ID. You also pick ideas, submit listings, and publish the community posts.
