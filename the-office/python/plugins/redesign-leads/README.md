# Redesign Leads

Finds local businesses that are **doing well but have a bad website** and lines them up for the Closer. **Nothing is sent until you attach a mockup**: your design eye is the closer.

## Setup
1. Create an apify.com account and copy your API token into `.env` as `APIFY_TOKEN`. Google Maps search is pay-per-use.
2. In `.env`, set:
   - `REDESIGN_SENDER_NAME`
   - `REDESIGN_PORTFOLIO`
   - `REDESIGN_BOOKING` (a Cal.com or Calendly link)
   - `REDESIGN_ADDRESS`: your postal address. The law requires it in commercial email.
   - `REDESIGN_PRICE_STARTER` and `REDESIGN_PRICE_PRO`
3. To send real email, connect the `smtp-email` plugin and set `DRY_RUN=0`.

## Daily loop (~1 hour of your time)
```bash
python plugins/redesign-leads/cli.py find "dentists" "Austin, TX" --limit 30
python plugins/redesign-leads/cli.py pending        # leads waiting for a mockup
# open workspace/closer/mockups/<business>.md → make a hero mockup (30–45 min)
python plugins/redesign-leads/cli.py mockup <lead-id> https://figma.com/...
python run.py night                                  # Closer emails + follows up; Ledger invoices on "won"
```
You can also run it through the AI agent: `python run.py ask redesign_scout "Find 30 roofers in Tampa"`.

## Scoring
- **Website score:** points for each problem found, such as no website, not loading, no HTTPS, not built for phones, slow, an old © year, a DIY builder, or no contact option.
- **Business health:** Google rating and number of reviews.
- **Lead score** = 65% website + 35% business health. Only leads scoring **70+** are saved, so the best leads are thriving businesses with weak websites.

## Tips
- Pick niches where a client is worth $2k+: dentists, lawyers, HVAC, roofers, med spas, chiropractors.
- Put their real logo, photos and best review in the mockup.
- Send 20–40 emails a day from a separate, warmed-up domain. Always honor "no thanks".
