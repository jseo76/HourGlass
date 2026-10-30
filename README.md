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
