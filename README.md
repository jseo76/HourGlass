# HourGlass

Two programs that check what a law firm billed against the work it actually produced.

| Program | What it does | Output |
|---|---|---|
| **WordWorth** (`wordworth/`) | Reads every paper the firm billed for, sorts every word (original writing, copied text, repeats, quotes, citations, form text, captions, signature blocks, exhibits), and divides what was billed by the words the lawyer actually wrote for the first time. Prices the writing at a typical drafting pace. | **Exhibit A**: summary pages, a cover sheet per paper, and every page with the original words highlighted in fluorescent yellow |
| **PadLock** (`padlock/`) | Reads every invoice entry and flags padded or unsupported charges (supervisor review, duplicate reading, several lawyers at one hearing, clerical work at lawyer rates, long calls with no task, markups, rate increases, the firm's own business, and more), each with the amount allowed and the record that would prove it. Reconciles payments and the trust account, including payments the firm never credited. | **Exhibit B**: categories, bottom line, payments and trust, every questioned charge |

Each program runs on its own. Run together, PadLock reads WordWorth's results, prices drafting by the word, and does not count it twice.

## Setup

```sh
pip install -r requirements.txt
python -m playwright install chromium
```

## Local WordWorth + PadLock website (Windows)

For **PadLock alone**, upload one or more whole itemized invoice PDFs or CSVs. The site groups charges by upload and invoice, sorts by first service date and generates Exhibit B. Expand an invoice to remove individual entries, or remove the entire invoice. Totals and the report refresh after removal; previous downloads and source files stay unchanged.

Choose **Upload Full Case** on the One Tenth homepage. The optional scanner animation illustrates the method on a sample motion, not the uploaded text. Use **View results** and the page selector to inspect each actual Exhibit A source page and count, including blank and excluded pages.

After setup with Python 3.12, double-click [Start HourGlass.cmd](website/Start%20HourGlass.cmd). Keep its window open. A browser opens on a private, random loopback port. Close the launcher to stop it. Do not expose this single-user tool to a network.

- **Browse files** or drop papers and invoices, then **Add files** as needed. Review or remove selections before pressing **Submit**. Nothing is sent to the local server until submission. Check inferred dates, types and tentative links under **Revise inputs**. Undated papers run last in upload order. See [Quick start](website/HOW%20TO%20USE%20HOURGLASS.txt). Download both PDFs before clearing or refreshing. No case database is maintained; browser, OS and temporary upload files may exist. Keep downloads private.
- For a real matter, import searchable, unlocked PDFs (200 MB per request). Use one item per file, including separate emails, not both the source files and a combined packet. OCR scanned pages first. Confirm date, type and ordering (same-day ties follow upload order). Mark comparison-only items **Reference**. Excluded page ranges still supply reference text. Use matching group IDs for jointly billed papers.
- Import one firm's invoices (Service/Expense, initials, MM/DD/YYYY, description, quantity, rate, total format) or UTF-8 CSV with columns `date,tk,desc,hours,rate,amount` and optional `invoice,role,kind` (ISO dates, kind time or expense). Verify every line, wrapped description and total; unsupported layouts, credits and nonbillable sections may not import. Enter missing charges manually. Amount controls billing; edit it when changing hours. Use consistent roles and initials. Link each writing charge to one group. Split mixed charges before linking; leave other groups blank. Enter direct payments separately from deposits, applications and refunds. Overrides apply only to unlinked charges; give an amount and reason.
- The site uses the archived letter/apostrophe tokenizer, eight-token matches and additional pleading rules, not the CLI's alphanumeric default. It estimates linked work at one editable rate. Review flags may retain full cost; model allowances are not verified contractual rates. Check captions, citations, excluded pages, missing sources and chronology. New text is not proof of authorship or time spent. This is a reconstruction, not a verified reproduction of a particular filing or legal advice.

Run `python -m unittest test_site` from `website` for the local browser and extraction checks.

## Run on the sample case

`sample_case/` builds a fictional California divorce, *In re Marriage of Hale*: 208 documents (864 pages) and 30 invoices from three firms, then runs both programs on it.

```sh
sh sample_case/build.sh
```

Results land in `sample_case/out/` (`reports/` holds the exhibits; `Read Me First.pdf` has the story and an answer key of every planted problem). Everything in the sample case is invented and marked SAMPLE.

## Run on a real case

Put a case in a folder (the *case folder*):

| File | Contents | Needed by |
|---|---|---|
| `case.json` | `{"title", "case_no", "banner"}` | both |
| `firms.json` | per firm: `name, short, client, lead` (timekeeper id), `people: {id: {name, role, rate, rate_changes: [{from, rate}]}}`, optional `discharged_on` | both |
| `documents.json` + `documents/*.pdf` | per document: `id, date, kind` (pleading, form, email, letter, memo, order, report, record), `file, title`, optional `main_pages, firm_business` | WordWorth |
| `entries.json` | every invoice line: `entry_id, firm, invoice, date, tk, name, role, hours, rate, amount, desc, kind` (time or expense), and `doc` = the paper a drafting entry produced | both |
| `ledger.json` | per firm: invoices with payments received, payments, trust, `missing` (payments not credited), `end_balance`, `trust_left` | PadLock |

```sh
python wordworth/engine.py CASE_DIR      # sort every word -> words.json
python wordworth/wordworth.py CASE_DIR   # Exhibit A per firm -> reports/, wordworth.json
python padlock/padlock.py CASE_DIR       # Exhibit B per firm -> reports/ (uses wordworth.json if present)
```

## Layout

```
wordworth/   engine.py (word sorting), wordworth.py (Exhibit A), report.py
padlock/     padlock.py (flags, reconciliation, Exhibit B), report.py
sample_case/ generators for the fictional case, export_case.py (writes the case folder), build.sh
```

## Searching USPTO patents (tools/uspto_search.py)

Searches USPTO patents and applications through the free Open Data Portal API.

1. Get a free API key at data.uspto.gov (sign in, then My ODP → API Key).
2. Copy `.env.example` to `.env` and put the key after `USPTO_API_KEY=`. `.env` is listed in `.gitignore`, so it never goes to GitHub.
3. Run, for example:
   - `python tools/uspto_search.py "original content" billing invoice`
   - `python tools/uspto_search.py --title "legal invoice"` (title words only)
   - `python tools/uspto_search.py --app 11130819` (one application)

Results print on screen and save to `results/` as a CSV (also never uploaded).
