# PadLock

Reads every invoice entry for a law firm and flags padded or unsupported charges: supervisor
review, duplicate reading, several lawyers at one hearing, clerical work billed at lawyer rates,
long calls with no task recorded, markups on outside costs, rate increases, the firm's own
business, and more. Each flag carries the amount allowed and the record that would prove the
charge. Also reconciles payments and the trust account, including payments the firm never
credited.

If `wordworth.json` is present in the case folder (from WordWorth), drafting time is priced by
the word there and is not counted again here.

Produces **Exhibit B**: categories, bottom line, payments and trust, and every questioned charge.

## Usage

```sh
python padlock.py CASE_DIR
```

`CASE_DIR` must contain:

| File | Contents |
|---|---|
| `case.json` | `{"title", "case_no", "banner"}` |
| `firms.json` | per firm: `name, short, client, lead`, `people`, optional `discharged_on` |
| `entries.json` | every invoice line (time or expense) |
| `ledger.json` | per firm: invoices, payments, trust, missing credits, balances |
| `documents.json` (optional) | marks the firm's own business letters |
| `wordworth.json` (optional) | from WordWorth; drafting entries already priced by the word |

Writes `CASE_DIR/reports/Exhibit B - <firm>.pdf` and `CASE_DIR/padlock.json`.

## Files

- `padlock.py` — flags, reconciliation, Exhibit B
- `report.py` — shared PDF rendering helpers

See the top-level [README](../README.md) for how PadLock and WordWorth run together.
